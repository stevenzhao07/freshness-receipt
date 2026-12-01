#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gen_action_policy.py — 从登记表派生"判定 → 动作"策略，按风险层级，不含任何阈值。

只有三个输入维度：家族（PASS / REFUSE / DEFER）、风险层级（动作可逆性）、动作集合
（proceed / degrade / escalate_human / halt）。没有分数、没有权重、没有阈值。

跑法：改层级或动作集合后重跑一次。
    python3 tools/gen_action_policy.py
"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REG = os.path.join(ROOT, "corpus", "semantic_registry.json")
OUT = os.path.join(ROOT, "corpus", "action_policy.json")

# 风险层级按"动作可逆性"分，不按"重要程度"分——重要程度无法机器判定，可逆性可以。
TIERS = [
    {
        "id": "T1_observable",
        "name": "read-only / observable",
        "reversible": True,
        "on": {"PASS": "proceed", "REFUSE": "halt", "DEFER": "degrade"},
        "degrade_means": "continue without using the credential: read cached data, skip the step, log the abstention",
    },
    {
        "id": "T2_reversible",
        "name": "reversible write (can be undone)",
        "reversible": True,
        "on": {"PASS": "proceed", "REFUSE": "halt", "DEFER": "escalate_human"},
        "degrade_means": "not available at this tier: a reversible write still changes state, so an unknown goes to a human",
    },
    {
        "id": "T3_irreversible",
        "name": "irreversible / external effect",
        "reversible": False,
        "on": {"PASS": "proceed", "REFUSE": "halt", "DEFER": "halt"},
        "degrade_means": "not available: no human escalation either, because the effect cannot be undone after the fact",
    },
]

ACTIONS = ["proceed", "degrade", "escalate_human", "halt"]

RULES = [
    "only the PASS family may ever map to proceed",
    "no tier may map REFUSE to proceed or degrade: a refusal is a decision, not a delay",
    "a higher tier may never be more permissive than a lower tier for the same family",
    "an irreversible tier may not use degrade: there is nothing to fall back to",
    "the policy contains no score, no weight, no threshold and no numeric confidence",
]


def main():
    reg = json.load(open(REG, encoding="utf-8"))
    doc = {
        "schema": "uibc.action_policy/v1",
        "generated_by": "tools/gen_action_policy.py — do not hand-edit",
        "families": reg["families"],
        "actions": ACTIONS,
        "rules": RULES,
        "tiers": TIERS,
    }
    json.dump(doc, open(OUT, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=2)
    print("wrote %s: %d tiers, %d actions, 0 numbers"
          % (os.path.relpath(OUT, ROOT), len(TIERS), len(ACTIONS)))


if __name__ == "__main__":
    main()
