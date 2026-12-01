#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""external_numbers.py — 对外说的话，数字得跟主张表同数。

`EXTERNAL-CLAIMS.md` 是唯一一份"可以照着念"的文件，它的数字过去五十四版从没被核过：
`number_audit.py` 只走 README 与 `docs/`，`check_claim_numbers.py` 核的是探针，
于是对外清单可以一直停在三四十版前的数字（二十五道门、七十一个链接、七十个页面），
而主张表里早已是四十三道门、七十三个链接、七十二个页面。

本门判三条：
  · 对外清单每一行的每一个数字，都必须在该 id 对应的 `CLAIMS.md` 行里出现过（数字统一成整数后比）
  · 数字必须按同样口径书写：`forty-seven` 与 `47` 视为同一个数，`twenty-five` 与 `43` 不是
  · 对外清单里的 id 必须能在 `CLAIMS.md` 找到（找不到就没法对账）

日期（形如 2026-12-02）不参与比较：它们是事实，不是计数。

用法：python3 tools/external_numbers.py
"""
import os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CLAIMS = os.path.join(ROOT, "CLAIMS.md")
EXTERNAL = os.path.join(ROOT, "EXTERNAL-CLAIMS.md")

UNITS = {w: i for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
    "fifteen sixteen seventeen eighteen nineteen".split())}
TENS = {w: (i + 2) * 10 for i, w in enumerate(
    "twenty thirty forty fifty sixty seventy eighty ninety".split())}
DATE = re.compile(r"\b20\d{2}-\d{2}-\d{2}\b")


def normalise(text):
    text = DATE.sub(" ", text)
    nums = set()
    for m in re.finditer(r"\b\d+\b", text):
        nums.add(int(m.group()))
    for m in re.finditer(r"\b[a-z]+(?:-[a-z]+)?\b", text.lower()):
        w = m.group()
        if "-" in w:
            a, b = w.split("-", 1)
            if a in TENS and b in UNITS:
                nums.add(TENS[a] + UNITS[b])
        elif w in TENS:
            nums.add(TENS[w])
        elif w in UNITS:
            nums.add(UNITS[w])
    for m in re.finditer(r"\b([a-z]+) hundred\b", text.lower()):
        base = UNITS.get(m.group(1)) or TENS.get(m.group(1))
        if base:
            nums.add(base * 100)
    return nums


def rows(path, cols=3):
    out = {}
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if not line.startswith("| C"):
                continue
            parts = [p.strip() for p in line.strip().strip("|").split("|")]
            if len(parts) < 2:
                continue
            cid = parts[0]
            out[cid] = parts[1]
    return out


def main():
    claims = rows(CLAIMS)
    ext = rows(EXTERNAL)
    if not ext:
        print("external numbers: 0 rows")
        print("  PROBLEM - the public list has no rows to audit")
        print("FAIL - nothing to check")
        return 1

    problems = []
    unknown = sorted(set(ext) - set(claims))
    if unknown:
        problems.append("public rows with no claim row to reconcile against: %s" % unknown)

    checked, drifted = 0, []
    for cid, said in ext.items():
        if cid not in claims:
            continue
        checked += 1
        allowed = normalise(claims[cid])
        said_nums = normalise(said)
        missing = sorted(said_nums - allowed)
        if missing:
            drifted.append("%s says %s, which the claim row does not" % (cid, missing))

    if drifted:
        problems.append("; ".join(drifted))

    print("external numbers: %d public rows | reconciled: %d | drifted: %d"
          % (len(ext), checked, len(drifted)))
    if problems:
        for pr in problems:
            print("  PROBLEM - %s" % pr)
        print("FAIL - a number you may say out loud has to be the number the claim table states")
        return 1
    print("PASS - every number in the public list appears in the claim row it is drawn from; "
          "the short list has not drifted away from the table it summarises")
    return 0


if __name__ == "__main__":
    sys.exit(main())
