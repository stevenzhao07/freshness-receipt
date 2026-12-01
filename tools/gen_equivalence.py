#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gen_equivalence.py — 从登记表派生"判定效果等价类 + 目标词表"，避免手抄出错。

等价类的定义只有一条：**同家族才可能等价**。等价表示"对下游决策效果相同、理由不同"，
不表示"含义相同"。REFUSE 家族内部 10 个词彼此等价（都是拒绝），DEFER 家族内部 10 个词
彼此等价（都是不知道）；PASS 家族只有 1 个词。跨家族一律不等价。

跑法：改登记表后重跑一次。
    python3 tools/gen_equivalence.py
"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REG = os.path.join(ROOT, "corpus", "semantic_registry.json")
EQ = os.path.join(ROOT, "corpus", "equivalence.json")

TARGETS = {
    "three_word": {"kind": "words", "map": {"PASS": "VALID", "REFUSE": "INVALID", "DEFER": "UNKNOWN"},
                   "note": "the smallest target that can hold all three families without loss"},
    "binary_legacy": {"kind": "words", "map": {"PASS": "VALID", "REFUSE": "INVALID"},
                      "note": "an older two-word target with no word for 'unknown'; every DEFER must be refused, not collapsed"},
    "score_only": {"kind": "numeric",
                   "note": "a numeric target; refused outright because a score cannot be re-computed"},
}


def main():
    reg = json.load(open(REG, encoding="utf-8"))
    entries = reg["entries"]
    classes = []
    for fam in reg["families"]:
        members = sorted(e["verdict"] for e in entries if e["family"] == fam)
        classes.append({
            "id": "EQ-" + fam,
            "family": fam,
            "members": members,
            "meaning": "same decision effect for the receiver, different reason; not the same meaning",
        })
    doc = {
        "schema": "uibc.verdict_equivalence/v1",
        "generated_by": "tools/gen_equivalence.py — do not hand-edit",
        "rules": [
            "equivalence only inside one family; a cross-family equality is a translation failure, not a convention",
            "equivalence never makes a verdict stronger: it is about effect, not about confidence",
            "every verdict belongs to exactly one class",
            "a target vocabulary that lacks a family's word must produce a refusal, never a fallback",
            "a translation must carry the reasonCode or it is unverifiable and must be refused",
            "no numeric target: a score cannot be recomputed by the receiver",
        ],
        "implication": [
            {"from": "EQ-DEFER", "to": "not EQ-PASS", "meaning": "not knowing is never evidence for usable"},
            {"from": "EQ-REFUSE", "to": "not EQ-PASS", "meaning": "a refusal is never retryable into usable without new evidence"},
        ],
        "classes": classes,
        "inbound": {
            "three_word": {"lossy": False, "map": {"VALID": "EQ-PASS", "INVALID": "EQ-REFUSE", "UNKNOWN": "EQ-DEFER"}},
            "binary_legacy": {"lossy": True, "map": {"VALID": "EQ-PASS", "INVALID": "EQ-REFUSE"}},
        },
        "targets": TARGETS,
    }
    json.dump(doc, open(EQ, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=2)
    print("wrote %s: %d classes covering %d verdicts, %d targets"
          % (os.path.relpath(EQ, ROOT), len(classes), sum(len(c["members"]) for c in classes), len(TARGETS)))


if __name__ == "__main__":
    main()
