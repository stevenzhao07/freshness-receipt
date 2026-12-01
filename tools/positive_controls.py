#!/usr/bin/env python3
"""positive_controls.py — 一个只会说不的校验器，与一个正确的校验器，输出完全一样。

前面十六件负控里，每一件都被拒。可"全部拒绝"这件事，一个把 return "REJECTED" 写在第一行的
残废实现也能做到，且成绩满分。所以负控必须有反面对照：**同一套规则、同一把钥匙，
一份新鲜、已锚、签名正确的回执必须被放行**。

本脚本给三件事：
  1. v5 规则集下，金标回执被放行（expect FRESH_VALID）；
  2. v6 规则集下，同一语义、按 v6 结构重签的金标回执也被放行；
  3. 负控语料里标为 FRESH_VALID 的件数为 0——否则"全拒"其实是"全放行"的反面错觉。

三条都是可复算的：钥匙在 corpus/keys.json（测试钥匙，公开），规则集在 reference/RULESET.json，
金标由 tools/forge.py 现场签。任何陌生人跑同一条命令，得到同一行数字。
"""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "reference"))

import revfresh
import revfresh_v6
import forge


def v6_gold(k, ev):
    # v6 的锚是 core 的成员（v5 里它坐在 core 旁边，既不在摘要里也不在签名里）。
    core = dict(ev["core"])
    core["anchor"] = dict(ev["anchor"])
    ev6 = {"core": core}
    rs = revfresh_v6.load_ruleset(os.path.join(ROOT, "reference", "RULESET.json"))
    payload = {
        "receiptId": "rcpt-positive-0001",
        "issuer": "issuer:example-org",
        "decidedAt": forge.T["decided"],
        "subjectKeyId": k["keyId"],
        "alg": "HMAC-SHA256",
        "rules": {"ruleVersion": rs["ruleVersion"], "skewSeconds": 300,
                  "ruleDigest": revfresh_v6.ruleset_digest(rs)},
        "decision": "allow",
        "keyStatus": {"resolver": "resolver:example", "status": "valid",
                      "checkedAt": forge.T["checked"],
                      "maxStalenessSeconds": forge.STALE,
                      "evidenceDigest": revfresh_v6.evidence_digest(ev6)},
    }
    return revfresh_v6.make_receipt(payload, k), ev6


def main():
    k = forge.key()
    ev = forge.evidence()
    rs5 = forge.ruleset()
    gold5 = forge.good(k, rs5, ev)
    r5 = revfresh.verify(gold5, forge.T["at"], k, ev, max_skew_seconds=300, ruleset=rs5)

    gold6, ev6 = v6_gold(k, ev)
    r6 = revfresh_v6.verify(gold6, forge.T["at"], k, ev6, max_skew_seconds=300)

    corpuses = {}
    for name in ("traps.json", "traps_v6.json"):
        path = os.path.join(ROOT, "corpus", name)
        cases = json.load(open(path, encoding="utf-8"))["cases"]
        corpuses[name] = sum(1 for c in cases if c.get("expected") == "FRESH_VALID")

    yes = (r5["verdict"] == "FRESH_VALID") + (r6["verdict"] == "FRESH_VALID")
    print("positive control (a fresh, anchored, correctly signed receipt must be accepted):")
    print("  v5 %-14s  %s" % (r5["verdict"], "ACCEPTED" if r5["verdict"] == "FRESH_VALID" else "REFUSED"))
    print("  v6 %-14s  %s" % (r6["verdict"], "ACCEPTED" if r6["verdict"] == "FRESH_VALID" else "REFUSED"))
    print("\nnegative corpus labelling:")
    for name, n in corpuses.items():
        print("  %-14s FRESH_VALID-labelled cases: %d" % (name, n))

    print("\npositive: %d/2 accepted | %d mislabelled golden case(s)"
          % (yes, sum(corpuses.values())))

    if yes != 2:
        print("\nFAIL - the verifier refuses a receipt that satisfies every rule it states;"
              " every negative control above is then worth nothing")
        return 1
    if sum(corpuses.values()) != 0:
        print("\nFAIL - a negative-control corpus carries a case labelled FRESH_VALID:"
              " the 'all refused' score is counting a case that was never meant to be refused")
        return 1
    print("\nPASS - the same rule set that refuses sixteen negative controls accepts a control that"
          " is fresh, anchored and correctly signed, so the refusals are a decision and not a constant")
    return 0


if __name__ == "__main__":
    sys.exit(main())
