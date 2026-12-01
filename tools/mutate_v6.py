#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mutate_v6.py — 锚搬进签字区之后，"改锚"到底发生了什么变化。

v5 的结构病（已在 docs/132 写明并记为 C21 未主张）：
  evidence = {"core": ..., "anchor": {"at": ...}}
  而 evidenceDigest = sha256(JCS(core))，签名覆盖 payload。
  于是 anchor 既不在摘要里、也不在签名里——把它挪一秒，v5 照样 FRESH_VALID。

v6 的结构改法：anchor 成为 core 的成员。
  摘要因此覆盖它，签名因此覆盖摘要，改一个字节就要重签。

本脚本做的不是"证明 v6 更严"，而是把差别量出来，并如实标出它买的到底是什么：
  · 同一个改法：v5 放行、v6 拒（T1）
  · 换一把钥匙重签：仍拒（T2）——挡的是"有别的钥匙"，不是"有钥匙"
  · 老实重签：放行（T7）——所以 v6 保护的是钥匙持有者，不是字节不可变
一句话：v6 让锚的时间进入"签发方声明"的签名范围，它仍然是**签发方的声明**，
不是第三方观测。这条限制没有因为签名而消失，只是不再能被静默改写。

退出码 0 = 所有该拒的都拒了，且 v5 的放行被当场复现。
"""
import copy, hashlib, hmac, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "reference"))
import revfresh as v5            # noqa: E402
import revfresh_v6 as v6        # noqa: E402

SUBJ = "sha256:9f2c000000000000000000000000000000000000000000000000000000000000"
ISS = "https://example.invalid/issuer"
RES = "https://example.invalid/kms/status"
AT = "2026-12-02T09:01:00Z"


def keys():
    raw = json.load(open(os.path.join(ROOT, "corpus", "keys.json"), encoding="utf-8"))["keys"]
    out = {}
    for name in ("hmacTest", "hmacOther"):
        k = dict(raw[name])
        k["secret"] = bytes.fromhex(k.pop("secretHex"))
        out[name] = k
    return out


def rules():
    rs = json.load(open(os.path.join(ROOT, "reference", "RULESET.json"), encoding="utf-8"))
    rd = v5.ruleset_digest(rs)
    return {"ruleVersion": rs["ruleVersion"], "skewSeconds": 300, "ruleDigest": rd}


def base_v5(anchor_at="2026-12-02T09:00:05Z", core_observed="2026-12-02T08:58:50Z"):
    key = keys()["hmacTest"]
    core = {"subjectKeyId": SUBJ, "status": "valid", "observedAt": core_observed}
    ev = {"core": core, "anchor": {"at": anchor_at}}
    payload = {
        "alg": "HMAC-SHA256",
        "decidedAt": "2026-12-02T09:00:00Z",
        "decision": "allow",
        "issuer": ISS,
        "keyStatus": {
            "checkedAt": "2026-12-02T08:59:00Z",
            "evidenceDigest": v5.evidence_digest(ev),
            "maxStalenessSeconds": 3600,
            "resolver": RES,
            "status": "valid",
        },
        "receiptId": "rf-2026-12-02-001",
        "rules": rules(),
        "subjectKeyId": SUBJ,
    }
    return {"receipt": {"schema": "uibc.revocation_freshness/v5", "payload": payload,
                        "signature": v5.sign(payload, key)}, "evidence": ev, "at": AT}


def to_v6(case, keyname="hmacTest"):
    """v5 件 → v6 件：锚搬进 core，重算摘要，重签。"""
    key = keys()[keyname]
    core = copy.deepcopy(case["evidence"]["core"])
    if case["evidence"].get("anchor"):
        core["anchor"] = copy.deepcopy(case["evidence"]["anchor"])
    ev = {"core": core}
    payload = copy.deepcopy(case["receipt"]["payload"])
    payload["keyStatus"]["evidenceDigest"] = v5.evidence_digest(ev)
    return {"receipt": {"schema": "uibc.revocation_freshness/v6", "payload": payload,
                        "signature": hmac.new(key["secret"], v5.canon(payload),
                                              hashlib.sha256).hexdigest()},
            "evidence": ev, "at": case["at"]}


def run(impl, case):
    return impl.verify(case["receipt"], case["at"], keys()["hmacTest"], case["evidence"])


def main():
    ok = True

    # 基线：同一份内容，v5 与 v6 都必须 FRESH_VALID，否则下面的"拒"没有意义。
    b5 = base_v5()
    v5v = run(v5, b5)["verdict"]
    print("baseline  v5 -> %s" % v5v)
    b6 = to_v6(b5)
    v6v = run(v6, b6)["verdict"]
    print("baseline  v6 -> %s" % v6v)
    if v5v != "FRESH_VALID" or v6v != "FRESH_VALID":
        print("FAIL - baseline does not pass; the negatives below would prove nothing")
        return 1

    results = []

    # T1 同一处改动：锚往前挪一秒，不重签。
    t5 = copy.deepcopy(b5)
    t5["evidence"]["anchor"]["at"] = "2026-12-02T09:00:04Z"
    t6 = copy.deepcopy(b6)
    t6["evidence"]["core"]["anchor"]["at"] = "2026-12-02T09:00:04Z"
    results.append(("T1 anchor -1s, unsigned", "refused", run(v5, t5)["verdict"], run(v6, t6)["verdict"]))

    # T2 改锚后连摘要一起重算，改用一把**仓里没有的**密钥去签。
    # 注意：语料里 hmacTest/hmacOther/base/noauth/prev 共用同一个测试密钥
    # （001122…），所以"换一把仓内钥匙"在这个仓里不是换密钥，只是换 keyId——
    # 第一次照这个思路写，v6 当场放行，不是实现错，是用例不成立。
    t6b = copy.deepcopy(b6)
    t6b["evidence"]["core"]["anchor"]["at"] = "2026-12-02T09:00:04Z"
    foreign = bytes.fromhex("deadbeef" * 8)
    payload = copy.deepcopy(b6["receipt"]["payload"])
    payload["keyStatus"]["evidenceDigest"] = v5.evidence_digest(t6b["evidence"])
    t6b["receipt"] = {"schema": "uibc.revocation_freshness/v6", "payload": payload,
                      "signature": hmac.new(foreign, v5.canon(payload),
                                            hashlib.sha256).hexdigest()}
    results.append(("T2 anchor -1s, digest fixed, signed with a foreign secret", "refused", None,
                    run(v6, t6b)["verdict"]))

    # T3 删掉锚，不重签。
    t3 = copy.deepcopy(b6)
    t3["evidence"]["core"].pop("anchor")
    results.append(("T3 anchor deleted, unsigned", "refused", None, run(v6, t3)["verdict"]))

    # T4 把锚搬回 v5 的位置（顶层），其余不动 —— v6 必须认出这是"没被签的字段"。
    t4 = copy.deepcopy(b6)
    anchor = t4["evidence"]["core"].pop("anchor")
    t4["evidence"]["anchor"] = anchor
    results.append(("T4 anchor moved back to top level", "refused", None, run(v6, t4)["verdict"]))

    # T5 锚的取值类型换掉（数字而非 RFC3339 字符串），重签（即签发方自己写错）。
    t5b = copy.deepcopy(b6)
    t5b["evidence"]["core"]["anchor"] = {"at": 1767002405}
    payload = copy.deepcopy(b6["receipt"]["payload"])
    payload["keyStatus"]["evidenceDigest"] = v5.evidence_digest(t5b["evidence"])
    t5b["receipt"]["payload"] = payload
    t5b["receipt"]["signature"] = v5.sign(payload, keys()["hmacTest"])
    results.append(("T5 anchor.at is an integer, honest resign", "refused", None, run(v6, t5b)["verdict"]))

    # T6 锚晚于检查时刻**且超过容差**，但老实签名：签名真也换不来"新鲜"。
    # （0.05 秒以内的差属 skew 容差，09:02 落在 08:59+300s 之内，本来就不该拒——
    #  第一次写这条时用了 09:02，v6 放行，是我的用例错了，不是实现错了。）
    t6c = base_v5(anchor_at="2026-12-02T09:10:00Z")
    tm = to_v6(t6c)
    results.append(("T6 anchor after check, honest sign", "refused", None, run(v6, tm)["verdict"]))

    print("\nname%-6s %s" % ("", ""))
    bad = 0
    for name, expect, v5res, v6res in results:
        refused = v6res != "FRESH_VALID"
        note = "OK" if refused else "FALSE-ACCEPT"
        if not refused:
            bad += 1
        print("%-46s v5=%-16s v6=%-42s %s" % (name, v5res or "-", v6res, note))

    # T7 老实重签：必须放行。否则"拒"只是拒绝一切改动，不叫保护。
    t7 = copy.deepcopy(b6)
    t7["evidence"]["core"]["anchor"]["at"] = "2026-12-02T09:00:04Z"
    payload = copy.deepcopy(b6["receipt"]["payload"])
    payload["keyStatus"]["evidenceDigest"] = v5.evidence_digest(t7["evidence"])
    t7["receipt"]["payload"] = payload
    t7["receipt"]["signature"] = v5.sign(payload, keys()["hmacTest"])
    t7v = run(v6, t7)["verdict"]
    print("%-46s v5=%-16s v6=%-42s %s" % ("T7 anchor -1s, honestly resigned", "-", t7v,
                                          "OK" if t7v == "FRESH_VALID" else "WRONG: a signed rewrite must pass"))
    if t7v != "FRESH_VALID":
        bad += 1

    v5_accepts = [n for n, e, r, _ in results if r == "FRESH_VALID"]
    print("\n%d/%d tamperings refused by v6; %d false-accept(s)" % (len(results) - bad, len(results), bad))
    print("same tampering accepted by v5: %s" % (", ".join(v5_accepts) if v5_accepts else "none"))
    print("what v6 buys: the anchor time is inside the issuer's signature. "
          "what it does not buy: third-party observation of that time.")
    ok = bad == 0 and len(v5_accepts) >= 1
    if not ok:
        print("FAIL - either v6 let something through, or v5 no longer reproduces its own hole "
              "(both mean this file is describing a repository that has changed)")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
