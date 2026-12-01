#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""chronology.py — 证据不能比你钉的收据还新。

有一类错，任何"内容对不对"的门都抓不到：**顺序错了**。
你的收据说"这些字节我核过"，而它引用的某份证据是第二天才生出来的。
每一份文件单独看都合法，只有时间线是假的。

本门不新增任何手写表，全部从已有数据推出，判四条：
  · 任何一份证据的产生日期，不得晚于收据自己的 stamp —— 你不能钉住还没发生的事
  · stamp 不得是将来
  · 同一名字、只差日期后缀的两份证据（如 linkcheck_20261201 / _20261202），后者必须严格晚于前者
  · 收据里的两次运行，必须晚于或等于所有证据里最新的一份

用法：python3 tools/chronology.py
"""
import datetime, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SHELF = os.path.join(ROOT, "corpus", "evidence_shelf.json")
PIN = os.path.join(ROOT, "evidence", "pinned_cross_os_20261202.json")

DATED = re.compile(r"^(.*?)(20\d{2}-\d{2}-\d{2}|\d{8}|20\d{2}-\d{2}-\d{2}T.*)$")


def parse(s):
    return datetime.date.fromisoformat(s[:10])


def stem(name):
    m = re.match(r"^(.*?)(?:_)?(20\d{6})(?:\..+)$", name)
    if m:
        return m.group(1).rstrip("_"), m.group(2)
    return None, None


def main():
    problems = []
    with open(SHELF, encoding="utf-8") as fh:
        shelf = json.load(fh)
    dated = {r["file"]: r["produced"] for r in shelf.get("files", []) if r.get("produced")}
    with open(PIN, encoding="utf-8") as fh:
        pin = json.load(fh)

    stamp = pin.get("stamp")
    if not isinstance(stamp, str) or len(stamp) < 10:
        print("chronology: 0 records")
        print("  PROBLEM - the pinned receipt carries no readable stamp")
        print("FAIL - there is no time line to check")
        return 1
    stamp_day = parse(stamp)
    now = datetime.date.today()

    if stamp_day > now:
        problems.append("the pinned receipt is dated in the future (%s)" % stamp)

    newest_day, newest_file = None, ""
    after = []
    for f, prod in dated.items():
        try:
            d = parse(prod)
        except ValueError:
            problems.append("%s: produced is not a real date (%r)" % (f, prod))
            continue
        if d > stamp_day:
            after.append("%s -> %s" % (f, prod))
        if newest_day is None or d > newest_day:
            newest_day, newest_file = d, f

    if after:
        problems.append("evidence produced after the receipt that pins it: %s" % after)

    pairs, reversed_pairs = 0, []
    by_stem = {}
    for f in dated:
        s, ds = stem(f)
        if s:
            by_stem.setdefault(s, []).append((f, ds))
    for s, rows in sorted(by_stem.items()):
        if len(rows) < 2:
            continue
        pairs += 1
        rows.sort(key=lambda r: r[1])
        prev = None
        for f, ds in rows:
            d = parse(dated[f])
            if prev is not None and d <= prev:
                reversed_pairs.append("%s is not later than the record it supersedes" % f)
            prev = d

    if reversed_pairs:
        problems.append("; ".join(reversed_pairs))

    runs = pin.get("runs") or []
    for r in runs:
        rid = r.get("where") or r.get("os") or "a run"
        if newest_day is not None and stamp_day < newest_day:
            problems.append("%s was recorded %s, before the newest evidence (%s, %s)"
                            % (rid, stamp, newest_file, newest_day))

    print("chronology: %d dated records | receipt: %s | newest evidence: %s %s | "
          "superseding pairs: %d | out of order: %d"
          % (len(dated), stamp_day.isoformat(), newest_file,
             newest_day.isoformat() if newest_day else "-", pairs,
             len(reversed_pairs) + len(after)))
    if problems:
        for pr in problems:
            print("  PROBLEM - %s" % pr)
        print("FAIL - every file is legal on its own, but the order they claim is not")
        return 1
    print("PASS - no record is newer than the receipt that pins it, and every 'later' record "
          "really is later than the one it supersedes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
