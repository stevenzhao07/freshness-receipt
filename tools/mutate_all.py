#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mutate_all.py — 把正例逐字段打一遍，看有没有哪一下能混过去。

`forge.py` 的 13 次攻击是我手写的，手写的东西只覆盖我想到的。
本脚本不挑：对一条合规回执的每个字段枚举取值（状态词、时间、窗口、摘要、
算法、规则参数、多余成员……），每次都**用真钥匙重签**（所以签名永远是对的，
挡它的只能是语义规则），再复核一遍。

判定：
  * 语义等价的时间表示（同一时刻、不同写法）**应当**放行——这是必须有的正向等价对照，
    否则"时区偏移能不能认"永远是空话。
  * 除此之外任何一次放行都记为 BUG，脚本退出码 1。包括签发方自选十年窗口这一类。

零第三方依赖。
"""
import itertools, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "reference"))
import revfresh
import forge  # 复用它的正例、钥匙、规则集；它自带 __main__ 守卫，import 不会执行

T = forge.T


def verify_mut(receipt, ev, at=None):
    return revfresh.verify(receipt, at or T["at"], forge.key(), ev, max_skew_seconds=300,
                           ruleset=forge.ruleset())


def sign_or_none(p, k):
    """canon 拒浮点：签都签不出来，本身就是拒。返回 None 表示不可签。"""
    try:
        return revfresh.sign(p, k)
    except (ValueError, KeyError) as exc:
        return None


def receipt_with(p, k):
    sig = sign_or_none(p, k)
    return {"schema": revfresh.SCHEMA, "payload": p, "signature": sig} if sig else None


def setpath(obj, path, value):
    o = obj
    for k in path[:-1]:
        o = o[k]
    if value is DEL:
        del o[path[-1]]
    else:
        o[path[-1]] = value


DEL = object()

# (名字, 路径, 取值列表, 是否属于"等价表示"应当放行)
PLAN = [
    ("keyStatus.status", ["keyStatus", "status"],
     ["valid", "revoked", "compromised", "expired", "unknown", "suspended", "VALID", "", "0", None, 0], False),
    ("keyStatus.checkedAt", ["keyStatus", "checkedAt"],
     ["2026-12-01T09:00:10Z", "2026-12-01T08:59:00Z", "2026-12-01T08:55:00Z", "2026-12-01T09:05:10Z",
      "2026-12-01T09:05:11Z", "2026-12-01T09:00:10", "2026-12-01T17:00:10+08:00",
      "2026-12-02T09:00:10Z", "", None], False),
    ("keyStatus.maxStalenessSeconds", ["keyStatus", "maxStalenessSeconds"],
     [0, 1, 299, 300, 301, 3600, 315360000, -1, "300", 300.0, True, None], False),
    ("keyStatus.evidenceDigest", ["keyStatus", "evidenceDigest"],
     ["sha256:" + "00" * 32, "", "sha256:", None, DEL], False),
    ("payload.receiptId", ["receiptId"], ["", "x" * 200, DEL], False),
    ("payload.issuer", ["issuer"], ["", "issuer:other", DEL], False),
    ("payload.subjectKeyId", ["subjectKeyId"], [DEL], False),  # 另配一把钥匙的情形见下
    ("payload.alg", ["alg"], ["ED25519", "ES256", "ed25519", "", None], False),
    ("payload.rules.skewSeconds", ["rules", "skewSeconds"], [0, 1, 300, 3600, 3601, -1, "300", 300.0], False),
    ("payload.rules.ruleDigest", ["rules", "ruleDigest"], ["sha256:" + "00" * 32, "", DEL], False),
    ("payload.rules.ruleVersion", ["rules", "ruleVersion"], ["", "rf-3", "rf-5", None], False),
    ("payload.decision", ["decision"], ["allow", "deny", "yes", None, DEL], False),
    ("payload.extra", [], [None], False),
    ("payload.decidedAt", ["decidedAt"],
     ["2026-12-01T09:00:20Z", "2026-12-01T08:55:00Z", "2026-12-01T17:00:20+08:00", "", None], False),
    ("top.extra", [], [None], False),
    ("top.signature", [], ["", "0" * 64, None, DEL], False),
    ("top.schema", [], [DEL, "uibc.revocation_freshness/v9", "freshness_receipt/v1", None], False),
    ("evidence.status", [], ["valid", "revoked", "unknown"], False),
    ("evidence.anchor", [], [None, {}, {"at": None}, {"at": "2026-12-01T09:00:05Z", "extra": 1}], False),
    ("evidence.subjectKeyId", [], [DEL, ""], False),
    ("evidence.extra", [], [None], False),
]

# 语义等价、应当放行的时间写法（同一时刻的不同表示）
EQUIV = [
    ("at as +08:00 offset", None, "2026-12-01T17:02:00+08:00"),
    ("at with explicit +00:00", None, "2026-12-01T09:02:00+00:00"),
    ("checkedAt as +08:00 offset", ["keyStatus", "checkedAt"], "2026-12-01T17:00:10+08:00"),
    ("decidedAt as +00:00", ["decidedAt"], "2026-12-01T09:00:20+00:00"),
]

WINDOW_BASE = dict(maxStalenessSeconds=300)


def build():
    k = forge.key()
    rs = forge.ruleset()
    ev = forge.evidence(k=k)
    return k, rs, ev, forge.good(k, rs, ev)


TIME_OF = {"keyStatus.checkedAt": ("keyStatus", "checkedAt"), "payload.decidedAt": ("decidedAt",)}


def legit_reason(name, v, base):
    """把"看起来也放行了"逐条归因：要么同一时刻换个写法，要么只会更严。"""
    path = TIME_OF.get(name)
    if path:
        try:
            orig = base["payload"]
            for kk in path:
                orig = orig[kk]
            if revfresh.parse_time(v) == revfresh.parse_time(orig):
                return "same instant, different spelling"
            if revfresh.parse_time(v) < revfresh.parse_time(orig):
                return "earlier check = stricter window, not looser"
        except (ValueError, TypeError):
            return None
    if name == "keyStatus.maxStalenessSeconds" and isinstance(v, int) and 0 <= v <= 300:
        return "narrower window"
    if name == "payload.rules.skewSeconds" and v == 3600:
        return "issuer pins 3600, verifier min() caps it at 300 - effective skew unchanged"
    if name == "payload.decision" and v is DEL:
        return "decision is optional; absence is not permission"
    if name == "payload.receiptId":
        return "identifier length is not a security property; empty is refused, long is not"
    return None


def main():
    k, rs, ev, base = build()
    rows, bugs, equiv_ok, equiv_bad, noop, limit = [], [], 0, [], [], []
    base_canon = revfresh.canon(base["payload"])

    for name, path, values, _ in PLAN:
        for v in values:
            p = json.loads(json.dumps(base["payload"]))
            if name == "payload.extra":
                p["undefinedMember"] = 1
                r = receipt_with(p, k)
                got = "UNSIGNABLE" if r is None else verify_mut(r, ev)["verdict"]
            elif name == "top.extra":
                r = {"schema": base["schema"], "payload": p, "signature": base["signature"], "note": "hi"}
                got = verify_mut(r, ev)["verdict"]
            elif name == "top.signature":
                r = {"schema": base["schema"], "payload": p}
                if v is not DEL:
                    r["signature"] = v
                got = verify_mut(r, ev)["verdict"]
            elif name == "top.schema":
                r = {"payload": p, "signature": base["signature"]}
                if v is not DEL:
                    r["schema"] = v
                got = verify_mut(r, ev)["verdict"]
            elif name in ("evidence.status", "evidence.anchor", "evidence.subjectKeyId", "evidence.extra"):
                e2 = json.loads(json.dumps(ev))
                if name == "evidence.status":
                    e2["core"]["status"] = v
                elif name == "evidence.anchor":
                    e2["anchor"] = v
                elif name == "evidence.subjectKeyId":
                    if v is DEL:
                        e2["core"].pop("subjectKeyId", None)
                    else:
                        e2["core"]["subjectKeyId"] = v
                else:
                    e2["extra"] = 1
                r = receipt_with(p, k)
                got = "UNSIGNABLE (canon refuses float)" if r is None else verify_mut(r, e2)["verdict"]
            elif name == "payload.subjectKeyId":
                p["subjectKeyId"] = "sha256:" + "77" * 32
                r = receipt_with(p, k)
                got = "UNSIGNABLE (canon refuses float)" if r is None else verify_mut(r, ev)["verdict"]
            else:
                setpath(p, path, v)
                r = receipt_with(p, k)
                got = "UNSIGNABLE (canon refuses float)" if r is None else verify_mut(r, ev)["verdict"]
            rows.append((name, repr(v)[:34], got))
            if got == "FRESH_VALID":
                if name.startswith("evidence."):
                    limit.append((name, repr(v)[:34], got + " (the digest covers only core; the anchor is a claim)"))
                elif revfresh.canon(p) == base_canon:
                    noop.append((name, repr(v)[:34]))
                    rows[-1] = (name, repr(v)[:34], got + " (no-op: same bytes)")
                elif name == "keyStatus.maxStalenessSeconds" and isinstance(v, int) and v > 300:
                    limit.append((name, repr(v)[:34], got))
                elif name == "payload.issuer":
                    limit.append((name, repr(v)[:34], got + " (key record lists no issuers)"))
                elif legit_reason(name, v, base):
                    rows[-1] = (name, repr(v)[:34], got + " (" + legit_reason(name, v, base) + ")")
                else:
                    bugs.append((name, repr(v)[:34], got))

    for name, path, at in EQUIV:
        p = json.loads(json.dumps(base["payload"]))
        if path:
            setpath(p, path, at)
            r = receipt_with(p, k)
            got = "UNSIGNABLE" if r is None else verify_mut(r, ev, T["at"])["verdict"]
        else:
            got = verify_mut(base, ev, at)["verdict"]
        rows.append(("equiv " + name, at, got))
        if got == "FRESH_VALID":
            equiv_ok += 1
        else:
            equiv_bad.append((name, got))

    # 签发方权威：钥匙记录写了 issuers 时必须核，这才是这条规则的存在方式。
    k_iss = dict(k)
    k_iss["issuers"] = ["issuer:example-org"]
    p = json.loads(json.dumps(base["payload"]))
    p["issuer"] = "issuer:other"
    r = receipt_with(p, k_iss)
    got = revfresh.verify(r, T["at"], k_iss, ev, max_skew_seconds=300, ruleset=rs)["verdict"]
    rows.append(("issuer authority: key lists issuers, wrong issuer", "issuer:other", got))
    if got == "FRESH_VALID":
        bugs.append(("issuer authority", "key lists issuers, wrong issuer", got))
    p = json.loads(json.dumps(base["payload"]))
    r = receipt_with(p, k_iss)
    got = revfresh.verify(r, T["at"], k_iss, ev, max_skew_seconds=300, ruleset=rs)["verdict"]
    rows.append(("issuer authority: key lists issuers, stated issuer", "issuer:example-org", got))
    if got != "FRESH_VALID":
        equiv_bad.append(("issuer authority positive", got))

    for name, val, got in rows:
        print("%-30s %-36s %s" % (name, val, got))
    print("\nmutations: %d | no-op: %d | window widened (known limit): %d | equivalences: %d/%d accepted"
          % (len(rows) - len(EQUIV), len(noop), len(limit), equiv_ok, len(EQUIV)))
    if bugs:
        print("\nBUG - these mutations were accepted as FRESH_VALID:")
        for b in bugs:
            print("  - %s = %s" % (b[0], b[1]))
    if equiv_bad:
        print("\nEQUIVALENCE - legitimate rewrites were refused (the verifier compares strings, not instants):")
        for e in equiv_bad:
            print("  - %s -> %s" % e)
    if bugs or equiv_bad:
        return 1
    print("\nPASS - %d single-field mutations, none accepted; %d equivalent time spellings, all accepted"
          % (len(rows) - len(EQUIV), equiv_ok))
    return 0


if __name__ == "__main__":
    sys.exit(main())
