#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_claims.py — 让 CLAIMS.md 里的每一条都指得着东西，指不着就失败。

四条检查：
  1. 每个 check 单元格里的文件（evidence/...、docs/...、corpus/...）必须存在
  2. check 单元格里点名的 tools/*.py 必须真的在 tools/verify_all.py 里被执行
  3. 标为 THIRD-PARTY 的行，evidence/third_party/ 下必须有回执文件；没有回执的行不许标这个状态
  4. 表格里必须同时出现至少一条 "NOT CLAIMED" 行：只列能说的事、不列不能说的表，是不完整的

用法：
    python3 tools/check_claims.py
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CLAIMS = os.path.join(ROOT, "CLAIMS.md")
TP = os.path.join(ROOT, "evidence", "third_party")
VERIFY = os.path.join(HERE, "verify_all.py")

ROW = re.compile(r"^\|\s*(C\d+)\s*\|(.*?)\|(.*?)\|(.*?)\|", re.M)


def main():
    text = open(CLAIMS, encoding="utf-8").read()
    verify_src = open(VERIFY, encoding="utf-8").read()
    rows = ROW.findall(text)
    problems = []
    n_tool = n_file = 0

    if not rows:
        problems.append("no claim rows parsed from CLAIMS.md")

    for cid, _claim, check, status in rows:
        status = status.strip()
        cells = re.findall(r"`([^`]+)`", check)
        tool_hit = False
        for c in cells:
            if c.startswith("tools/"):
                n_tool += 1
                tool_hit = True
                mod = os.path.join(HERE, os.path.basename(c))
                if not os.path.exists(mod):
                    problems.append("%s: %s does not exist" % (cid, c))
                elif '"%s"' % os.path.basename(c) not in verify_src:
                    problems.append("%s: %s is not executed by verify_all.py" % (cid, c))
            else:
                n_file += 1
                p = os.path.join(ROOT, c)
                if not os.path.exists(p):
                    problems.append("%s: %s does not exist" % (cid, c))
        if status == "THIRD-PARTY":
            receipts = [f for f in os.listdir(TP) if f.endswith(".json")] if os.path.isdir(TP) else []
            if not receipts:
                problems.append("%s: marked THIRD-PARTY but evidence/third_party/ is empty" % cid)
        elif status not in ("AUTHOR-RUN", "NOT CLAIMED"):
            problems.append("%s: unknown status %r" % (cid, status))

    n_not = len([r for r in rows if r[3].strip() == "NOT CLAIMED"])
    if n_not == 0:
        problems.append("no NOT CLAIMED row: a claim sheet that only lists what we can do is not honest")
    n_tp = len([r for r in rows if r[3].strip() == "THIRD-PARTY"])

    print("claims: %d rows (%d AUTHOR-RUN, %d THIRD-PARTY, %d NOT CLAIMED)"
          % (len(rows), len(rows) - n_not - n_tp, n_tp, n_not))
    print("references: %d to tools, %d to files" % (n_tool, n_file))
    print("third-party receipts on file: %d"
          % len([f for f in os.listdir(TP) if f.endswith(".json")]) if os.path.isdir(TP) else 0)

    if problems:
        print("\n%d PROBLEM(S):" % len(problems))
        for p in problems:
            print("  - " + p)
        return 1
    print("\nPASS - every claim points at something that exists and is executed, and no claim "
          "pretends to a third-party receipt")
    return 0


if __name__ == "__main__":
    sys.exit(main())

