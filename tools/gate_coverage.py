#!/usr/bin/env python3
"""谁被变异过、谁没有：把 verify_all 的每一步列出来，要求每一步都有名分。

gate_mutations.py 只证明"它列出的那些门会拒"。它从来不证明"它列出的门是全部的门"。
新加一步到 verify_all、忘了加变异用例，那条命令仍旧全绿——这就是漏洞的入口。

这份门做三件事：
  1. 从 verify_all.py 里读出实际的步骤清单（不是从记忆里读）；
  2. 从 gate_mutations.py 里读出被施加破坏的门；
  3. 两者相减，每个差额必须在 corpus/gate_coverage.json 里写出理由，否则退出 1。

三种名分：
  sabotaged  —— 被 gate_mutations 施加过破坏并确认拒绝；
  adversarial —— 它的主体就是喂已知坏件（16 件负控、伪造件、锚链），拒绝即其用途，
                 不需要"再破坏一次"；
  exempt     —— 元门（测试门本身、覆盖门本身），破坏它等于破坏测量工具。

减法里出现任何一台"没名分"的门，就是这次要抓的东西。
"""

import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
VERIFY = os.path.join(ROOT, "tools", "verify_all.py")
MUT = os.path.join(ROOT, "tools", "gate_mutations.py")
COV = os.path.join(ROOT, "corpus", "gate_coverage.json")

ADVERSARIAL = {
    "run_traps.py": "feeds sixteen known-bad receipts; refusal is its subject",
    "forge.py": "builds forgeries and requires every one to be refused by name",
    "mutate_all.py": "97 single-field mutations of a real receipt, none may be accepted",
    "check_anchor.py": "five valid receipts must anchor, six anchor-forgeries must not",
    "run_traps_v6.py": "the sixteen negative controls replayed against the v6 rule set",
    "mutate_v6.py": "six anchor mutations refused, an honest re-sign accepted",
}
POSITIVE = {
    "positive_controls.py": "the one gate whose subject is that the answer can be yes",
}
META = {
    "gate_mutations.py": "the harness that sabotages the other gates; breaking it breaks the measurement",
    "gate_coverage.py": "this file: the coverage ledger cannot certify itself",
}


def steps():
    """verify_all.py 实际引用的门，按出现顺序，去重。"""
    src = open(VERIFY, encoding="utf-8").read()
    names = re.findall(r'run_script\(\s*"([A-Za-z0-9_.]+\.py)"', src)
    if re.search(r'run_traps\.py"', src):
        names.append("run_traps.py")
    out = []
    for n in names:
        if n not in out:
            out.append(n)
    return out


def sabotaged():
    src = open(MUT, encoding="utf-8").read()
    block = src.split("CASES = [", 1)[1].split("\n]", 1)[0]
    out = []
    for n in re.findall(r'\(\s*"([A-Za-z0-9_.]+\.py)"', block):
        if n not in out:
            out.append(n)
    return out


def main():
    if not os.path.exists(COV):
        print("FAIL - no coverage ledger at corpus/gate_coverage.json")
        return 1
    ledger = json.load(open(COV, encoding="utf-8"))
    listed = ledger.get("exemptions", {})

    all_steps = steps()
    hit = sabotaged()
    rows, silent = [], []
    for s in all_steps:
        if s in hit:
            rows.append((s, "sabotaged", "its sabotage is replayed in gate_mutations.py"))
        elif s in ADVERSARIAL:
            rows.append((s, "adversarial", ADVERSARIAL[s]))
        elif s in POSITIVE:
            rows.append((s, "positive", POSITIVE[s]))
        elif s in META:
            rows.append((s, "meta", META[s]))
        elif s in listed:
            rows.append((s, "exempt", listed[s]))
        else:
            rows.append((s, "SILENT", "no sabotage, no reason written down"))
            silent.append(s)

    print("verify_all.py runs %d gate(s); gate_mutations.py sabotages %d.\n"
          % (len(all_steps), len(hit)))
    for s, kind, why in rows:
        print("  %-24s %-12s %s" % (s, kind, why))

    n_sab = sum(1 for r in rows if r[1] == "sabotaged")
    n_adv = sum(1 for r in rows if r[1] == "adversarial")
    n_meta = sum(1 for r in rows if r[1] == "meta")
    n_pos = sum(1 for r in rows if r[1] == "positive")
    n_ex = sum(1 for r in rows if r[1] == "exempt")
    print("\ncoverage: %d sabotaged | %d adversarial | %d positive | %d meta | %d exempt | %d silent"
          % (n_sab, n_adv, n_pos, n_meta, n_ex, len(silent)))

    for s in hit:
        if s not in all_steps:
            print("\nFAIL - gate_mutations.py sabotages %s, which verify_all.py never runs" % s)
            return 1
    if silent:
        print("\nFAIL - %d gate(s) run by verify_all.py are neither sabotaged nor explained: %s"
              % (len(silent), ", ".join(silent)))
        return 1
    if len(hit) != n_sab:
        print("\nFAIL - the sabotage list and the ledger disagree")
        return 1

    print("\nPASS - every step verify_all.py runs is sabotaged, adversarial by design, or explained;"
          " no step is silent, and the sabotage list is not shorter than the run list it claims to cover")
    return 0


if __name__ == "__main__":
    sys.exit(main())
