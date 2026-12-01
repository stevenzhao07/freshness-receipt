#!/usr/bin/env python3
"""revfresh.py — 撤销/密钥现状新鲜度的回执格式（原型 v0.2）。

相比 v0.1 的三处硬化：
  1) 状态证据可被验证：keyStatus.evidenceDigest 必须等于 sha256(JCS(evidence.core))。
  2) 证据自带时间锚，且锚必须不晚于观测时刻——否则解析器可以事后伪造"当时有效"。
  3) 支持非对称签名（Ed25519），alg 在签名载荷内，算法标签不可替换。

词表（closed）：
  FRESH_VALID
  STALE_KEY_STATUS
  REVOKED
  INDETERMINATE_UNKNOWN_STATUS
  INDETERMINATE_NO_KEY_STATUS
  INDETERMINATE_FUTURE_ANCHOR
  INDETERMINATE_EVIDENCE_NOT_ANCHORED_BEFORE_CHECK
  REJECTED_EVIDENCE_MISMATCH
  REJECTED_UNSIGNED_FIELD
  REJECTED_BAD_SIGNATURE
  REJECTED_MALFORMED

核心只用标准库；Ed25519 分支需要第三方库 cryptography（记为可选依赖）。
"""
# （v6 派生件，由 tools/fork_v6.py 从 reference/revfresh.py 机械生成。
#  差别只有一处：时间锚在被签的核心里，不在核心旁边。除下方五处外逐字节同 v5。）


from __future__ import annotations

import hashlib
import hmac
import json
import re
import os
from datetime import datetime, timedelta, timezone

SCHEMA = "uibc.revocation_freshness/v6"
# 同一个版本有两个名字：仓内用语与对外用语。二者等价——此前构建期改名曾让包内验证器
# 把仓库语料全判 REJECTED_MALFORMED，而门看不见（第 21 轮实测）。名字不该决定结论。
SCHEMA_ALIASES = (SCHEMA, "freshness_receipt/v6")

ALGS = {"HMAC-SHA256", "ED25519"}
VALID_STATUS = {"valid", "revoked", "compromised", "expired", "unknown", "suspended"}
DENY_STATUS = {"revoked", "compromised", "expired"}

VERDICTS = [
    "FRESH_VALID",
    "STALE_KEY_STATUS",
    "REVOKED",
    "INDETERMINATE_UNKNOWN_STATUS",
    "INDETERMINATE_SUSPENDED",
    "INDETERMINATE_NO_KEY_STATUS",
    "INDETERMINATE_FUTURE_ANCHOR",
    "INDETERMINATE_EVIDENCE_NOT_ANCHORED_BEFORE_CHECK",
    "INDETERMINATE_EVIDENCE_OBSERVED_TOO_EARLY",
    "INDETERMINATE_EVIDENCE_OBSERVED_AFTER_CHECK",
    "INDETERMINATE_EVIDENCE_ANCHOR_BEFORE_OBSERVATION",
    "REJECTED_EVIDENCE_MISMATCH",
    "REJECTED_KEY_ID_MISMATCH",
    "REJECTED_UNSIGNED_FIELD",
    "REJECTED_BAD_SIGNATURE",
    "REJECTED_MALFORMED",
    "REJECTED_UNKNOWN_RULESET",
    "INDETERMINATE_EVIDENCE_NOT_SUPPLIED",
    "INDETERMINATE_SUPERSESSION_UNVERIFIED",
    "REJECTED_UNSUPPORTED_SCHEMA",
    "REJECTED_UNSUPPORTED_ALGORITHM",
]

REQUIRED_PAYLOAD = ("receiptId", "issuer", "decidedAt", "subjectKeyId", "alg", "rules")
REQUIRED_STATUS = ("resolver", "status", "checkedAt", "maxStalenessSeconds", "evidenceDigest")
# 封闭成员表：载荷里多一个键就判结构错。宁愿升级 schema，也不让未定义字段悄悄挂上。
ALLOWED_PAYLOAD = frozenset(REQUIRED_PAYLOAD + ("decision", "keyStatus", "supersedes", "remediation",
                                                "issuerKeyId", "previousKeyId"))
# profile v5（可选字段，均为加法；不写则与 v4 行为一致）：
#   issuerKeyId  — 签发方自称使用的钥匙标识，必须等于 subjectKeyId；把"谁签的"钉在钥匙上。
#   previousKeyId— 轮换前的那把钥匙标识，用于一条一跳到的前件链；链本身仍需登记簿才能跨跳验证。
ISSUER_KEY_ID = "issuerKeyId"
PREVIOUS_KEY_ID = "previousKeyId"
# 机器可读的拒绝理由：判定词给人看，reasonCode 给程序对账。值随判定固定，不随环境变化。
REASON_CODES = {
    "FRESH_VALID": "RF-01",
    "STALE_KEY_STATUS": "RF-02",
    "REVOKED": "RF-03",
    "INDETERMINATE_UNKNOWN_STATUS": "RF-04",
    "INDETERMINATE_SUSPENDED": "RF-05",
    "INDETERMINATE_NO_KEY_STATUS": "RF-06",
    "INDETERMINATE_FUTURE_ANCHOR": "RF-07",
    "INDETERMINATE_EVIDENCE_NOT_ANCHORED_BEFORE_CHECK": "RF-08",
    "INDETERMINATE_EVIDENCE_OBSERVED_TOO_EARLY": "RF-09",
    "INDETERMINATE_EVIDENCE_OBSERVED_AFTER_CHECK": "RF-10",
    "INDETERMINATE_EVIDENCE_ANCHOR_BEFORE_OBSERVATION": "RF-11",
    "REJECTED_EVIDENCE_MISMATCH": "RF-12",
    "REJECTED_KEY_ID_MISMATCH": "RF-13",
    "REJECTED_UNSIGNED_FIELD": "RF-14",
    "REJECTED_BAD_SIGNATURE": "RF-15",
    "REJECTED_MALFORMED": "RF-16",
    "REJECTED_UNKNOWN_RULESET": "RF-17",
    "INDETERMINATE_EVIDENCE_NOT_SUPPLIED": "RF-18",
    "INDETERMINATE_SUPERSESSION_UNVERIFIED": "RF-19",
    "REJECTED_UNSUPPORTED_SCHEMA": "RF-20",
    "REJECTED_UNSUPPORTED_ALGORITHM": "RF-21",
}
ALLOWED_STATUS = frozenset(REQUIRED_STATUS)
# v2：判定参数必须钉在签名载荷里，否则“当时按什么规则判的”不可复现。
ALLOWED_RULES = frozenset({"ruleVersion", "skewSeconds", "ruleDigest"})
MAX_PINNED_SKEW = 3600


def canon(obj) -> bytes:
    """JCS 受限子集：键排序、紧凑分隔符、UTF-8、数字限整数（含浮点即拒）。"""

    def no_float(o, path="$"):
        if isinstance(o, float):
            raise ValueError(f"float not allowed at {path}")
        if isinstance(o, dict):
            for k, v in o.items():
                no_float(v, f"{path}.{k}")
        elif isinstance(o, list):
            for i, v in enumerate(o):
                no_float(v, f"{path}[{i}]")

    no_float(obj)
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def parse_time(s: str) -> datetime:
    if not isinstance(s, str):
        raise ValueError("time must be a string")
    t = s[:-1] + "+00:00" if s.endswith("Z") else s
    dt = datetime.fromisoformat(t)
    if dt.tzinfo is None:
        raise ValueError("time must carry a timezone")
    return dt.astimezone(timezone.utc)


def zfmt(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def want_alg(key: dict) -> str:
    return "ED25519" if key.get("alg") == "ED25519" else "HMAC-SHA256"


def sign(payload: dict, key: dict) -> str:
    alg = payload.get("alg")
    if alg == "HMAC-SHA256":
        return hmac.new(key["secret"], canon(payload), hashlib.sha256).hexdigest()
    if alg == "ED25519":
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        return Ed25519PrivateKey.from_private_bytes(key["privateKey"]).sign(canon(payload)).hex()
    raise ValueError(f"unsupported alg: {alg!r}")


def signature_ok(payload: dict, sig, key: dict) -> bool:
    alg = payload.get("alg")
    if not isinstance(sig, str) or key.get("alg") != alg:
        return False
    if alg == "HMAC-SHA256":
        return hmac.compare_digest(sig, hmac.new(key["secret"], canon(payload), hashlib.sha256).hexdigest())
    if alg == "ED25519":
        try:
            from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
            Ed25519PublicKey.from_public_bytes(bytes.fromhex(key["publicKey"])).verify(bytes.fromhex(sig), canon(payload))
            return True
        except Exception:
            return False
    return False


def make_receipt(payload: dict, key: dict) -> dict:
    """alg 必须在签名载荷内；未知顶层成员不写。"""
    payload.setdefault("alg", want_alg(key))
    return {"schema": SCHEMA, "payload": payload, "signature": sign(payload, key)}


def evidence_digest(evidence: dict) -> str:
    return "sha256:" + hashlib.sha256(canon(evidence["core"])).hexdigest()


def _check_evidence(ks: dict, evidence, checked: datetime, skew: int, decided_at_s, subject_key_id) -> dict | None:
    """证据给出时必验；不给出则不假装验过（detail 里 evidenceChecked=false）。

    v1 增加四条"声称与观测必须一致"的规则（E1–E4）：证据真实不等于它与回执所述一致。
    """
    if evidence is None:
        return None
    if not isinstance(evidence, dict):
        return {"verdict": "REJECTED_MALFORMED", "why": "evidence is not an object"}
    if "anchor" in evidence:
        return {"verdict": "REJECTED_UNSIGNED_FIELD",
                "why": "v6: the anchor must live inside the signed core; a top-level anchor is unsigned"}
    unknown = set(evidence) - {"core"}
    if unknown:
        return {"verdict": "REJECTED_MALFORMED", "why": f"unknown evidence members: {sorted(unknown)}"}
    core = evidence.get("core")
    # anchor 缺席是「没锚」而非「结构错」：留给下面的锚判定给出 INDETERMINATE，
    # 否则 v6 会把「拒得对」降级成「拒错理由」（12 号件当场抓出这条）。
    if not isinstance(core, dict) or set(core) - {"anchor"} != {"subjectKeyId", "status", "observedAt"}:
        return {"verdict": "REJECTED_MALFORMED", "why": "evidence.core must carry exactly subjectKeyId/status/observedAt"}
    try:
        digest = evidence_digest(evidence)
    except ValueError as exc:
        return {"verdict": "REJECTED_MALFORMED", "why": f"evidence not canonicalizable: {exc}"}
    if digest != ks["evidenceDigest"]:
        return {"verdict": "REJECTED_EVIDENCE_MISMATCH", "computed": digest, "stated": ks["evidenceDigest"]}
    # E1 证据所说的对象必须就是回执所述的对象。否则可以拿"另一把有效钥匙"的证据给这把背锅。
    if core["subjectKeyId"] != subject_key_id:
        return {"verdict": "REJECTED_EVIDENCE_MISMATCH",
                "why": "evidence is about another key", "evidenceSubject": core["subjectKeyId"],
                "receiptSubject": subject_key_id}
    # E2 回执自称的状态必须就是证据观测到的状态。假的证据可以伪造，真的证据只能被忽略——这条堵"忽略"。
    if core["status"] != ks["status"]:
        return {"verdict": "REJECTED_EVIDENCE_MISMATCH",
                "why": "stated status disagrees with observed status",
                "stated": ks["status"], "observed": core["status"]}
    anchor = core.get("anchor")
    if not isinstance(anchor, dict) or not anchor.get("at"):
        return {"verdict": "INDETERMINATE_EVIDENCE_NOT_ANCHORED_BEFORE_CHECK", "why": "evidence carries no time anchor"}
    try:
        anchored_at = parse_time(anchor["at"])
        observed_at = parse_time(core["observedAt"])
        decided_at = parse_time(decided_at_s)
    except ValueError as exc:
        return {"verdict": "REJECTED_MALFORMED", "why": f"anchor.at: {exc}"}
    if anchored_at > checked + timedelta(seconds=skew):
        return {"verdict": "INDETERMINATE_EVIDENCE_NOT_ANCHORED_BEFORE_CHECK",
                "anchorAt": anchor["at"], "checkedAt": ks["checkedAt"]}
    # 锚不得晚于回执签发时刻：否则可在签发后补造"当时有效"的证据。
    if decided_at is not None and anchored_at > decided_at + timedelta(seconds=skew):
        return {"verdict": "INDETERMINATE_EVIDENCE_NOT_ANCHORED_BEFORE_CHECK",
                "anchorAt": anchor["at"], "decidedAt": decided_at_s, "why": "anchor after signed decision time"}
    # 观测不得比观测时刻早太多：把旧观测当新观测用等于绕开陈旧窗口。
    if observed_at < checked - timedelta(seconds=int(ks["maxStalenessSeconds"])):
        return {"verdict": "INDETERMINATE_EVIDENCE_OBSERVED_TOO_EARLY",
                "observedAt": core["observedAt"], "checkedAt": ks["checkedAt"]}
    # E3 观测时刻不得晚于检查时刻：未来观测尚未发生，不能当作已知。
    if observed_at > checked + timedelta(seconds=skew):
        return {"verdict": "INDETERMINATE_EVIDENCE_OBSERVED_AFTER_CHECK",
                "observedAt": core["observedAt"], "checkedAt": ks["checkedAt"]}
    # E6 锚不得早于它所锚定的观测：早于观测的锚，锚的不是这次观测。
    if anchored_at < observed_at - timedelta(seconds=skew):
        return {"verdict": "INDETERMINATE_EVIDENCE_ANCHOR_BEFORE_OBSERVATION",
                "anchorAt": anchor["at"], "observedAt": core["observedAt"]}
    # E4 检查时刻不得晚于被观测时刻太多：否则可自称"更晚才知道"，把陈旧窗口向后平移。
    if checked > observed_at + timedelta(seconds=skew):
        return {"verdict": "REJECTED_EVIDENCE_MISMATCH",
                "why": "status checked well after the observation it reports",
                "checkedAt": ks["checkedAt"], "observedAt": core["observedAt"]}
    return None


def ruleset_digest(rs: dict) -> str:
    """规则集的摘要：对除 ruleDigest 之外的全部内容取 SHA-256。改名换内容必被发现。"""
    body = {k: v for k, v in rs.items() if k != "ruleDigest"}
    return "sha256:" + hashlib.sha256(canon(body)).hexdigest()


_RULESET_CACHE: dict = {}


def load_ruleset(path: str | None = None) -> dict | None:
    """找到规则集文件（默认与本模块同目录），失败返回 None——调用方据此 fail closed。"""
    key = path or os.path.join(os.path.dirname(os.path.abspath(__file__)), "RULESET.json")
    if key in _RULESET_CACHE:
        return _RULESET_CACHE[key]
    try:
        with open(key, encoding="utf-8") as fh:
            rs = json.load(fh)
    except Exception:
        rs = None
    _RULESET_CACHE[key] = rs
    return rs


def _judge_core(receipt: dict, at: str, key: dict, evidence=None, max_skew_seconds: int = 300,
                ruleset: dict | None = None, parent: dict | None = None,
                previous_key: dict | None = None, max_staleness_seconds: int | None = None) -> dict:
    """验证一条回执。任何不确定都 fail closed。"""
    if not isinstance(receipt, dict):
        return {"verdict": "REJECTED_MALFORMED", "why": "receipt is not an object"}
    sch = receipt.get("schema")
    if sch not in SCHEMA_ALIASES:
        # v4：认得出版本形状但这一版不认识，与"根本不是本格式"要能分开。
        # 前者是"你该升级了"，后者是"这是个坏件/伪造"。混为一谈会让依赖方无从判断。
        if isinstance(sch, str) and re.match(r"^(uibc\.revocation_freshness|freshness_receipt)/v\d+$", sch):
            return {"verdict": "REJECTED_UNSUPPORTED_SCHEMA", "stated": sch,
                    "supported": list(SCHEMA_ALIASES)}
        return {"verdict": "REJECTED_MALFORMED", "why": f"schema must be one of {SCHEMA_ALIASES}"}
    payload = receipt.get("payload")
    if not isinstance(payload, dict):
        return {"verdict": "REJECTED_MALFORMED", "why": "payload is not an object"}
    for field in REQUIRED_PAYLOAD:
        if field not in payload:
            return {"verdict": "REJECTED_MALFORMED", "why": f"payload.{field} missing"}
    extra = set(payload) - ALLOWED_PAYLOAD
    if extra:
        return {"verdict": "REJECTED_MALFORMED", "why": f"payload has undefined members: {sorted(extra)}"}
    if not isinstance(payload.get("alg"), str):
        return {"verdict": "REJECTED_MALFORMED", "why": "payload.alg is not a string"}
    # 标识不是装饰：空 issuer / 空 receiptId 让"谁签的、签的哪一条"无从引用。
    for ident in ("issuer", "receiptId"):
        if not isinstance(payload.get(ident), str) or not payload[ident].strip():
            return {"verdict": "REJECTED_MALFORMED", "why": f"payload.{ident} must be a non-empty string"}

    # v2：判定参数来自签名载荷，不来自验证方环境。验证方只能收紧，不能放宽。
    rules = payload.get("rules")
    if not isinstance(rules, dict):
        return {"verdict": "REJECTED_MALFORMED", "why": "payload.rules is not an object"}
    if set(rules) != ALLOWED_RULES:
        return {"verdict": "REJECTED_MALFORMED", "why": f"rules must carry exactly {sorted(ALLOWED_RULES)}"}
    if not isinstance(rules.get("ruleVersion"), str) or not rules["ruleVersion"]:
        return {"verdict": "REJECTED_MALFORMED", "why": "rules.ruleVersion must be a non-empty string"}
    pinned = rules.get("skewSeconds")
    if not isinstance(pinned, int) or isinstance(pinned, bool) or pinned < 0 or pinned > MAX_PINNED_SKEW:
        return {"verdict": "REJECTED_MALFORMED", "why": f"rules.skewSeconds must be an integer in 0..{MAX_PINNED_SKEW}"}
    # 有效偏差 = min(钉住的, 验证方上限)。放宽只能由签发方在签名内做，不能由验证方在环境里做。
    skew = min(pinned, max_skew_seconds)

    # v3：规则集必须可指认到内容，而不只是一个名字。名字相同的两份内容会给出不同结论。
    rs = ruleset if ruleset is not None else load_ruleset()
    if not isinstance(rs, dict):
        return {"verdict": "REJECTED_UNKNOWN_RULESET", "why": "rule registry unavailable; cannot check the rules the receipt names"}
    if rules["ruleVersion"] != rs.get("ruleVersion"):
        return {"verdict": "REJECTED_UNKNOWN_RULESET",
                "why": "ruleVersion not in the local registry", "stated": rules["ruleVersion"],
                "known": rs.get("ruleVersion")}
    stated_digest = rules.get("ruleDigest")
    if not isinstance(stated_digest, str) or not stated_digest.startswith("sha256:"):
        return {"verdict": "REJECTED_MALFORMED", "why": "rules.ruleDigest must be a sha256: string"}
    if stated_digest != ruleset_digest(rs):
        return {"verdict": "REJECTED_UNKNOWN_RULESET",
                "why": "rule set content differs from the digest the receipt pins",
                "stated": stated_digest, "registry": ruleset_digest(rs)}

    # v4：算法不再是代码里的常量，而是规则集里的登记项。换算法 = 换规则集，不是换代码。
    algs = rs.get("algorithms") or {}
    if not isinstance(algs, dict) or not algs:
        return {"verdict": "REJECTED_UNKNOWN_RULESET", "why": "rule set carries no algorithms registry"}
    accepted = {a for a, st in algs.items() if st in ("required", "recommended")}
    if payload["alg"] not in accepted:
        if payload["alg"] in algs:
            return {"verdict": "REJECTED_UNSUPPORTED_ALGORITHM", "stated": payload["alg"],
                    "accepts": sorted(accepted), "registryStatus": algs[payload["alg"]]}
        return {"verdict": "REJECTED_MALFORMED", "why": f"alg not in the registry: {payload['alg']!r}"}

    if "keyStatus" in receipt:
        return {"verdict": "REJECTED_UNSIGNED_FIELD", "why": "keyStatus present outside signed payload"}
    unknown = set(receipt) - {"schema", "payload", "signature"}
    if unknown:
        return {"verdict": "REJECTED_MALFORMED", "why": f"unknown top-level members: {sorted(unknown)}"}

    if not signature_ok(payload, receipt.get("signature"), key):
        return {"verdict": "REJECTED_BAD_SIGNATURE"}

    # 密钥身份绑定：验证方持有的密钥若声明了 keyId，必须与回执的 subjectKeyId 一致。
    if key.get("keyId") is not None and key["keyId"] != payload.get("subjectKeyId"):
        return {"verdict": "REJECTED_KEY_ID_MISMATCH", "keyId": key["keyId"], "subjectKeyId": payload.get("subjectKeyId")}

    # profile v5：签发方自称的钥匙标识，必须就是签这一下的那把。
    # 不写则沿用旧语义；写了却指向别处，等于让钥匙替另一把背书，直接拒。
    if ISSUER_KEY_ID in payload:
        ik = payload[ISSUER_KEY_ID]
        if not isinstance(ik, str) or not ik:
            return {"verdict": "REJECTED_MALFORMED", "why": "issuerKeyId must be a non-empty string"}
        if ik != payload.get("subjectKeyId"):
            return {"verdict": "REJECTED_KEY_ID_MISMATCH", "why": "issuerKeyId names a key other than the subject",
                    "issuerKeyId": ik, "subjectKeyId": payload.get("subjectKeyId")}
        if key.get("keyId") is not None and ik != key["keyId"]:
            return {"verdict": "REJECTED_KEY_ID_MISMATCH", "why": "issuerKeyId disagrees with the verifying key",
                    "issuerKeyId": ik, "keyId": key["keyId"]}
    # 钥匙只能为它被授权的签发方签字。钥匙记录若登记了 issuers，回执自称的 issuer 必须在其中——
    # 这条堵的是"钥匙没绑签发方，偷到钥匙就能冒充任意机构"（第 37 号实测的洞）。
    allowed_issuers = key.get("issuers")
    if isinstance(allowed_issuers, list) and payload.get("issuer") not in allowed_issuers:
        return {"verdict": "REJECTED_KEY_ID_MISMATCH", "why": "this key is not authorized for the stated issuer",
                "issuer": payload.get("issuer"), "keyId": key.get("keyId")}

    # profile v5：轮换前件。标识层的一跳，链的跨跳仍需登记簿，这里只核到给出的那一把。
    prev = payload.get(PREVIOUS_KEY_ID)
    if prev is not None:
        if not isinstance(prev, str) or not prev:
            return {"verdict": "REJECTED_MALFORMED", "why": "previousKeyId must be a non-empty string"}
        if prev == payload.get("subjectKeyId"):
            return {"verdict": "REJECTED_MALFORMED", "why": "previousKeyId names the signing key itself"}
        if previous_key is None:
            return {"verdict": "INDETERMINATE_SUPERSESSION_UNVERIFIED",
                    "why": "rotation predecessor not supplied", "previousKeyId": prev}
        if previous_key.get("keyId") != prev:
            return {"verdict": "INDETERMINATE_SUPERSESSION_UNVERIFIED",
                    "why": "supplied predecessor is a different key",
                    "previousKeyId": prev, "suppliedKeyId": previous_key.get("keyId")}

    # v4：可选的前件引用与修复证据。形状错了直接结构拒收，不做"尽力理解"。
    sup = payload.get("supersedes")
    if sup is not None and (not isinstance(sup, str) or not sup):
        return {"verdict": "REJECTED_MALFORMED", "why": "supersedes must be a non-empty receiptId string"}
    rem = payload.get("remediation")
    if rem is not None:
        if not isinstance(rem, dict) or set(rem) != {"digest", "at"}:
            return {"verdict": "REJECTED_MALFORMED", "why": "remediation must carry exactly digest and at"}
        if not isinstance(rem["digest"], str) or not rem["digest"].startswith("sha256:"):
            return {"verdict": "REJECTED_MALFORMED", "why": "remediation.digest must be a sha256: string"}
        try:
            parse_time(rem["at"])
        except (ValueError, TypeError):
            return {"verdict": "REJECTED_MALFORMED", "why": "remediation.at unparsable"}

    ks = payload.get("keyStatus")
    if ks is None:
        return {"verdict": "INDETERMINATE_NO_KEY_STATUS", "why": "no keyStatus block; absence is not validity"}
    if not isinstance(ks, dict):
        return {"verdict": "REJECTED_MALFORMED", "why": "keyStatus is not an object"}
    for field in REQUIRED_STATUS:
        if field not in ks:
            return {"verdict": "REJECTED_MALFORMED", "why": f"keyStatus.{field} missing"}
    extra = set(ks) - ALLOWED_STATUS
    if extra:
        return {"verdict": "REJECTED_MALFORMED", "why": f"keyStatus has undefined members: {sorted(extra)}"}
    if ks["status"] not in VALID_STATUS:
        return {"verdict": "REJECTED_MALFORMED", "why": f"status outside closed vocabulary: {ks['status']!r}"}

    # E5 自报的 decision 与 keyStatus 必须自洽：载荷里两处说法不能相反。
    if "decision" in payload:
        dec = payload["decision"]
        if dec not in ("allow", "deny"):
            return {"verdict": "REJECTED_MALFORMED", "why": f"decision must be allow|deny: {dec!r}"}
        if dec == "allow" and ks["status"] != "valid":
            return {"verdict": "REJECTED_MALFORMED", "why": "decision=allow contradicts keyStatus.status"}
        if dec == "deny" and ks["status"] == "valid":
            return {"verdict": "REJECTED_MALFORMED", "why": "decision=deny contradicts keyStatus.status"}

    try:
        now = parse_time(at)
        checked = parse_time(ks["checkedAt"])
        if not isinstance(ks["maxStalenessSeconds"], int) or isinstance(ks["maxStalenessSeconds"], bool):
            return {"verdict": "REJECTED_MALFORMED", "why": "maxStalenessSeconds must be an integer"}
        stale = int(ks["maxStalenessSeconds"])
    except (ValueError, TypeError) as exc:
        return {"verdict": "REJECTED_MALFORMED", "why": str(exc)}
    if stale < 0:
        return {"verdict": "REJECTED_MALFORMED", "why": "maxStalenessSeconds must be >= 0"}

    # 可选：验证方自设的陈旧上限。签发方选窗口，验证方可以只收紧不收宽——
    # 与 skew 同一条方向规则（见第 130 号记录，2026-12-02 自查发现）。
    if max_staleness_seconds is not None:
        try:
            cap = int(max_staleness_seconds)
        except (TypeError, ValueError):
            return {"verdict": "REJECTED_MALFORMED", "why": "verifier staleness cap is not an integer"}
        if cap < 0:
            return {"verdict": "REJECTED_MALFORMED", "why": "verifier staleness cap must be >= 0"}
        stale = min(stale, cap)

    if checked > now + timedelta(seconds=skew):
        return {"verdict": "INDETERMINATE_FUTURE_ANCHOR", "checkedAt": ks["checkedAt"], "at": at, "skewUsed": skew}

    ev = _check_evidence(ks, evidence, checked, skew, payload.get("decidedAt"),
                         payload.get("subjectKeyId"))
    if ev is not None:
        return ev

    checked_flag = evidence is not None
    # v4：前件引用必须可核。撤销不是单调的这件事，靠这里补：恢复必须带修复证据。
    if sup is not None:
        if parent is None:
            return {"verdict": "INDETERMINATE_SUPERSESSION_UNVERIFIED",
                    "why": "supersedes names a predecessor but no predecessor was supplied",
                    "supersedes": sup, "ruleDigest": rules.get("ruleDigest")}
        pp = parent.get("payload") or {}
        if pp.get("receiptId") != sup:
            return {"verdict": "INDETERMINATE_SUPERSESSION_UNVERIFIED",
                    "why": "supplied predecessor is a different record", "supersedes": sup}
        try:
            if parse_time(pp.get("decidedAt")) > parse_time(payload.get("decidedAt")):
                return {"verdict": "INDETERMINATE_SUPERSESSION_UNVERIFIED",
                        "why": "predecessor is later than the record that supersedes it"}
        except (ValueError, TypeError):
            return {"verdict": "REJECTED_MALFORMED", "why": "predecessor decidedAt unparsable"}
        pstatus = (pp.get("keyStatus") or {}).get("status")
        if pstatus in DENY_STATUS and ks["status"] == "valid":
            if rem is None:
                return {"verdict": "INDETERMINATE_SUPERSESSION_UNVERIFIED",
                        "why": "restoring from a denied state requires a remediation record",
                        "predecessorStatus": pstatus}
            try:
                if parse_time(rem["at"]) < parse_time((pp.get("keyStatus") or {}).get("checkedAt")):
                    return {"verdict": "INDETERMINATE_SUPERSESSION_UNVERIFIED",
                            "why": "remediation predates the denial it claims to repair"}
            except (ValueError, TypeError):
                return {"verdict": "REJECTED_MALFORMED", "why": "remediation or predecessor checkedAt unparsable"}

    if ks["status"] in DENY_STATUS:
        return {"verdict": "REVOKED", "status": ks["status"], "checkedAt": ks["checkedAt"], "evidenceChecked": checked_flag}
    if ks["status"] == "unknown":
        return {"verdict": "INDETERMINATE_UNKNOWN_STATUS", "checkedAt": ks["checkedAt"], "evidenceChecked": checked_flag}
    if ks["status"] == "suspended":
        return {"verdict": "INDETERMINATE_SUSPENDED", "checkedAt": ks["checkedAt"], "evidenceChecked": checked_flag}

    end = checked + timedelta(seconds=stale)
    if now > end:
        return {"verdict": "STALE_KEY_STATUS", "checkedAt": ks["checkedAt"], "windowEnd": zfmt(end),
                "overshootSeconds": int((now - end).total_seconds()), "evidenceChecked": checked_flag,
                "skewUsed": skew, "ruleVersion": rules["ruleVersion"], "ruleDigest": rules.get("ruleDigest")}
    # v4：放行才需要证据。"没查"不是"查过没问题"；拒绝与不确定不需要证据支撑。
    if not checked_flag:
        return {"verdict": "INDETERMINATE_EVIDENCE_NOT_SUPPLIED",
                "why": "no evidence supplied; a clean result cannot be asserted without it",
                "checkedAt": ks["checkedAt"], "ruleDigest": rules.get("ruleDigest")}
    return {"verdict": "FRESH_VALID", "checkedAt": ks["checkedAt"], "windowEnd": zfmt(end),
            "remainingSeconds": int((end - now).total_seconds()), "evidenceChecked": checked_flag,
            "skewUsed": skew, "ruleVersion": rules["ruleVersion"], "ruleDigest": rules.get("ruleDigest")}


def verify(receipt: dict, at: str, key: dict, evidence=None, max_skew_seconds: int = 300,
           ruleset: dict | None = None, parent: dict | None = None,
           previous_key: dict | None = None, max_staleness_seconds: int | None = None) -> dict:
    """对外入口：跑一遍判定，再把机器可读的 reasonCode 附上。

    reasonCode 不参与签名、不参与判定：它是给对账方看的稳定编号。
    判定词会随措辞演进，编号不会——否则日志与工单无法跨版本对上。
    """
    r = _judge_core(receipt, at, key, evidence, max_skew_seconds, ruleset, parent, previous_key,
                    max_staleness_seconds)
    r["reasonCode"] = REASON_CODES.get(r.get("verdict"), "RF-00")
    return r

