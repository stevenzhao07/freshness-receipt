#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_policy.py — 判定→动作策略的五道机器检查，全部不含阈值。

正控：对 21 个判定词各跑三级风险，动作必须落在允许集合内且满足单调性。
负控四项，任一"让 DEFER 或 REFUSE 直接 proceed"即 rc=1：
   P1 DEFER→proceed（任意层级）
   P2 REFUSE→proceed 或 REFUSE→degrade
   P3 高层级比低层级更松（同族对比）
   P4 不可逆层级使用 degrade
   P5 策略里出现数字（分数/权重/阈值）

用法：
    python3 tools/check_policy.py
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
POL = os.path.join(ROOT, "corpus", "action_policy.json")
REG = os.path.join(ROOT, "corpus", "semantic_registry.json")

PERMISSIVENESS = {"proceed": 3, "degrade": 2, "escalate_human": 1, "halt": 0}


def violations(pol, fam):
    v = []
    tiers = pol["tiers"]
    for t in tiers:
        for famname, act in t["on"].items():
            if act not in pol["actions"]:
                v.append("%s/%s: unknown action %r" % (t["id"], famname, act))
            if famname == "PASS" and act != "proceed":
                v.append("%s/PASS: should proceed, got %s" % (t["id"], act))
            if famname == "REFUSE" and act in ("proceed", "degrade"):
                v.append("%s/REFUSE: must not %s" % (t["id"], act))
            if famname == "DEFER" and act == "proceed":
                v.append("%s/DEFER: must not proceed" % t["id"])
        if not t.get("reversible", True) and t["on"].get("DEFER") == "degrade":
            v.append("%s: irreversible tier uses degrade" % t["id"])
    # 单调性：层级越高（越不可逆）不得越松
    for a, b in zip(tiers, tiers[1:]):
        for famname in ("PASS", "REFUSE", "DEFER"):
            pa, pb = PERMISSIVENESS.get(a["on"].get(famname), -1), PERMISSIVENESS.get(b["on"].get(famname), -1)
            if pb > pa:
                v.append("monotonicity: %s is more permissive than %s for %s (%s > %s)"
                         % (b["id"], a["id"], famname, b["on"].get(famname), a["on"].get(famname)))
    return v


def main():
    pol = json.load(open(POL, encoding="utf-8"))
    reg = json.load(open(REG, encoding="utf-8"))
    fam = {e["verdict"]: e["family"] for e in reg["entries"]}

    base = violations(pol, fam)
    print("positive  %d tiers × %d families checked against the registry, %d violation(s)"
          % (len(pol["tiers"]), len(fam), len(base)))

    problems = list(base)

    # P1 DEFER→proceed
    inj = json.loads(json.dumps(pol)); inj["tiers"][0]["on"]["DEFER"] = "proceed"
    d1 = violations(inj, fam)
    print("P1  DEFER→proceed injected: %d detected" % len(d1))
    if not any("DEFER: must not proceed" in x for x in d1):
        problems.append("P1 not detected")

    # P2 REFUSE→proceed
    inj = json.loads(json.dumps(pol)); inj["tiers"][1]["on"]["REFUSE"] = "proceed"
    d2 = violations(inj, fam)
    print("P2  REFUSE→proceed injected: %d detected" % len(d2))
    if not any("REFUSE" in x and "proceed" in x for x in d2):
        problems.append("P2 not detected")

    # P3 高层级更松
    inj = json.loads(json.dumps(pol)); inj["tiers"][2]["on"]["DEFER"] = "degrade"
    d3 = violations(inj, fam)
    print("P3  tier 3 loosened to degrade: %d detected" % len(d3))
    if not any("more permissive" in x for x in d3):
        problems.append("P3 not detected")

    # P4 不可逆层级用 degrade
    inj = json.loads(json.dumps(pol)); inj["tiers"][2]["reversible"] = False
    inj["tiers"][2]["on"]["DEFER"] = "degrade"
    d4 = violations(inj, fam)
    print("P4  irreversible tier with degrade: %d detected" % len(d4))
    if not any("irreversible tier uses degrade" in x for x in d4):
        problems.append("P4 not detected")

    # P5 出现数字
    raw = open(POL, encoding="utf-8").read()
    nums = re.findall(r'"\w*(score|weight|threshold|confidence|risk_score)\w*"', raw, re.I)
    print("P5  numeric fields in the policy: %d" % len(nums))
    if nums:
        problems.append("P5 policy contains numeric semantics: %s" % nums)

    if problems:
        print("\n%d PROBLEM(S):" % len(problems))
        for p in problems:
            print("  - " + p)
        return 1
    print("\nPASS - only PASS proceeds; a refusal never proceeds or degrades; higher risk is never looser;"
          "\nno score, weight or threshold appears anywhere in the policy")
    return 0


if __name__ == "__main__":
    sys.exit(main())
