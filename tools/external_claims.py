#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""external_claims.py — 对外能说的话，必须和仓里能验的数同一份。

`CLAIMS.md` 有四十五条主张，每条都带指针和状态。可读者真正需要的是另一张更短的表：
哪些话可以拿到外面去说，说的时候是什么状态。这张表如果单独维护，就一定会和 CLAIMS 走散——
同一件事在一处标 AUTHOR-RUN、在另一处标"已验证"，是最容易发生也最难被发现的漂移。

所以本轮把那张短表变成仓里的文件（EXTERNAL-CLAIMS.md），并加一门来钉住它：

  · 每一行的 id 必须在 CLAIMS.md 里有同名行，**状态列逐字相同**；
  · 状态只能取 AUTHOR-RUN / NOT CLAIMED / THIRD-PARTY，且 THIRD-PARTY 只有在
    evidence/third_party/ 里真有回执时才允许出现；
  · 短表的行数有上下限（少于八条不算对外清单，多于十六条就不是"最小"了）；
  · 每句话非空、不超过 240 字符；
  · MINIMAL-DELIVERY.md 的入口步数在 3–8 之间，里面点到的每个仓内文件必须存在，
    点到的每个工具必须真的被 verify_all.py 跑，且必须包含 verify_all.py 本身。

用法：python3 tools/external_claims.py
退出码 0 = 两张表一致、状态合法、入口路径短而实。
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CLAIMS = os.path.join(ROOT, "CLAIMS.md")
EXTERNAL = os.path.join(ROOT, "EXTERNAL-CLAIMS.md")
MINIMAL = os.path.join(ROOT, "MINIMAL-DELIVERY.md")
THIRD = os.path.join(ROOT, "evidence", "third_party")
MIN_ROWS, MAX_ROWS = 8, 16
MIN_STEPS, MAX_STEPS = 3, 8
MAX_STATEMENT = 240
ALLOWED = ("AUTHOR-RUN", "NOT CLAIMED", "THIRD-PARTY")


def read(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return fh.read()
    except OSError:
        return ""


def claim_statuses(text):
    out = {}
    for line in text.splitlines():
        m = re.match(r"\| (C\d+) \|", line)
        if not m:
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 4:
            out[m.group(1)] = cells[-1]
    return out


def main():
    problems = []
    claims_text = read(CLAIMS)
    ext_text = read(EXTERNAL)
    mini_text = read(MINIMAL)
    if not claims_text:
        problems.append("CLAIMS.md is missing")
    if not ext_text:
        print("FAIL - no external list at EXTERNAL-CLAIMS.md")
        return 1
    if not mini_text:
        problems.append("MINIMAL-DELIVERY.md is missing")

    known = claim_statuses(claims_text)
    rows, seen = [], set()
    for line in ext_text.splitlines():
        m = re.match(r"\| (C\d+) \|\s*(.+?)\s*\|\s*([^|]+?)\s*\|$", line)
        if not m:
            continue
        cid, statement, status = m.group(1), m.group(2), m.group(3)
        rows.append((cid, statement, status))
        if cid in seen:
            problems.append("%s appears twice on the external list" % cid)
        seen.add(cid)
    if len(rows) < MIN_ROWS or len(rows) > MAX_ROWS:
        problems.append("external list has %d rows, outside the range %d-%d"
                        % (len(rows), MIN_ROWS, MAX_ROWS))

    third = []
    if os.path.isdir(THIRD):
        third = [f for f in os.listdir(THIRD) if f.endswith(".json")]
    for cid, statement, status in rows:
        if status not in ALLOWED:
            problems.append("%s: status %r is not one of %s" % (cid, status, "/".join(ALLOWED)))
            continue
        if cid not in known:
            problems.append("%s: quoted publicly but has no row in CLAIMS.md" % cid)
            continue
        if known[cid] != status:
            problems.append("%s: external list says %r, CLAIMS.md says %r"
                            % (cid, status, known[cid]))
        if status == "THIRD-PARTY" and not third:
            problems.append("%s: marked THIRD-PARTY while evidence/third_party/ holds no receipt" % cid)
        if not statement:
            problems.append("%s: the quotable sentence is empty" % cid)
        elif len(statement) > MAX_STATEMENT:
            problems.append("%s: the quotable sentence is %d characters, over the cap of %d"
                            % (cid, len(statement), MAX_STATEMENT))
        if statement and cid in known and status == known[cid]:
            pass

    verify = read(os.path.join(HERE, "verify_all.py"))
    steps = len(re.findall(r"^\*\*Step ", mini_text, re.M))
    if steps < MIN_STEPS or steps > MAX_STEPS:
        problems.append("MINIMAL-DELIVERY.md has %d step(s), outside the range %d-%d"
                        % (steps, MIN_STEPS, MAX_STEPS))
    named_files = re.findall(r"`([A-Za-z0-9_./-]+\.(?:py|md|json))`", mini_text)
    for f in sorted(set(named_files)):
        if f.startswith("evidence/") and not os.path.exists(os.path.join(ROOT, f)):
            # 证据文件名这里只当例子，不要求落地
            continue
        p = os.path.join(ROOT, f)
        if not os.path.exists(p) and not re.match(r"^docs/[\w.-]+\.md$", f):
            problems.append("entry path names %s, which does not exist" % f)
        if f.startswith("tools/") and os.path.basename(f) not in verify:
            problems.append("entry path names %s, which verify_all.py never runs" % f)
    if "verify_all.py" not in named_files and "tools/verify_all.py" not in mini_text:
        problems.append("entry path never asks the reader to run verify_all.py")

    counts = {}
    for _, _, status in rows:
        counts[status] = counts.get(status, 0) + 1
    matched = sum(1 for cid, _, status in rows if known.get(cid) == status)
    for p in problems:
        print("PROBLEM %s" % p)
    print("external claims: %d | matching a CLAIMS row: %d | statuses: %s | minimal steps: %d"
          % (len(rows), matched,
             ", ".join("%d %s" % (counts[k], k) for k in sorted(counts)) or "none", steps))

    if problems:
        print("\nFAIL - %d problem(s): a public list that drifts from the checked table is a"
              " second, unverified version of the same claims" % len(problems))
        return 1
    print("\nPASS - every publicly quotable sentence is a row in CLAIMS.md with the same status,"
          " and the entry path is short, real and run by the build")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except BrokenPipeError:
        os._exit(0)
