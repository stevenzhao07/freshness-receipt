#!/usr/bin/env python3
"""runner_controls.py — 六台"对抗即其用途"的运行器，逐台说清它有没有正面对照。

上一版给校验器补了正面对照，但那台对照只覆盖参考实现。仓里另有六台运行器，它们
的活是喂坏件、要求被拒；它们的 100% 拒绝率和"把第一行写成 return 退出1"看不出区别，
除非有至少一件它**必须放行**的件。

本门不发明结论，只做两件事：
  1. 六台都必须在这份台账里有名分：verified（并有可跑的正则，现场跑出来必须命中）
     或 absent（并写清为什么没有、缺的是哪一半）；
  2. 声称 verified 的，现场跑一遍、正则必须命中——台账写"有"，实际没有，就退出 1。

所以"3 台有对照、3 台没有"这句话是可以被复算的，不是我记得。
"""

import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PY = sys.executable
LEDGER = os.path.join(ROOT, "corpus", "runner_controls.json")

REQUIRED = ["forge.py", "mutate_all.py", "check_anchor.py",
            "run_traps.py", "run_traps_v6.py", "mutate_v6.py"]


def main():
    if not os.path.exists(LEDGER):
        print("FAIL - no runner-control ledger at corpus/runner_controls.json")
        return 1
    doc = json.load(open(LEDGER, encoding="utf-8"))
    rows = doc.get("runners", {})

    verified = absent = 0
    problems = []
    for name in REQUIRED:
        row = rows.get(name)
        if not row:
            print("FAIL %-20s not in the ledger: a runner whose positive side is unstated" % name)
            problems.append(name)
            continue
        if row.get("status") == "verified":
            regex = row.get("accepts")
            r = subprocess.run([PY, os.path.join(HERE, name)], cwd=ROOT,
                               capture_output=True, text=True, encoding="utf-8", errors="replace")
            out = (r.stdout or "") + (r.stderr or "")
            hit = bool(regex and re.search(regex, out))
            print("%-4s %-20s verified   %s" % ("OK" if hit else "FAIL", name,
                                               "accepts a control it must accept" if hit else
                                               "ledger claims a control the runner never shows"))
            if not hit:
                problems.append(name)
            else:
                verified += 1
        elif row.get("status") == "absent":
            why = (row.get("why") or "").strip()
            print("%-4s %-20s absent     %s" % ("OK" if why else "FAIL", name,
                                               why or "no reason written"))
            if not why:
                problems.append(name)
            else:
                absent += 1
        else:
            print("FAIL %-20s unknown status %r" % (name, row.get("status")))
            problems.append(name)

    print("\nrunner controls: %d verified | %d declared absent | %d problem(s)"
          % (verified, absent, len(problems)))
    if problems:
        print("\nFAIL - %d runner(s) do not say where their positive side is" % len(problems))
        return 1
    if verified + absent != len(REQUIRED):
        print("\nFAIL - the ledger and this file disagree about how many runners exist")
        return 1
    print("\nPASS - every refusal runner either shows a control it accepts, or states in writing that it"
          " has none and which half is missing; nothing here is silently assumed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
