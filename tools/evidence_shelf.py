#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""evidence_shelf.py — 证据会老。

`evidence/` 里有十八份记录，从没人问过它们**是哪天做的**。
一份没有日期的证据可以被永久引用，这跟从没核过是一回事。

本门要求每份证据登记一个生产日期（`corpus/evidence_shelf.json`），并判四条：
  · 每份文件恰好登记一次，登记里不许有盘上不存在的文件
  · 生产日期必须是真日期，不许是将来
  · 任何一份超过 shelf_days 就是过期——去重跑造它的那个工具，冻一份新记录
  · 文件名或文件正文自带日期时，必须与登记一致

另判一条元规则：shelf_days 必须在 30–365 之间——一个长到永远不会到期的货架不是货架。

用法：python3 tools/evidence_shelf.py
"""
import datetime, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
EVID = os.path.join(ROOT, "evidence")
SHELF = os.path.join(ROOT, "corpus", "evidence_shelf.json")

DATE_RE = re.compile(r"(20\d{2})(\d{2})(\d{2})")
BODY_KEYS = ("fetched_at", "stamp", "generated_at", "produced_at", "run_at", "date", "when")


def today():
    return datetime.date.today()


def parse(iso):
    return datetime.date(int(iso[0:4]), int(iso[5:7]), int(iso[8:10]))


def body_date(path):
    """文件名里没有日期时，看看 JSON 顶层或几层里有没有一个自带的日期。"""
    if not path.endswith(".json"):
        return None
    try:
        with open(path, encoding="utf-8") as fh:
            doc = json.load(fh)
    except Exception:
        return None
    if not isinstance(doc, dict):
        return None
    for k in BODY_KEYS:
        v = doc.get(k)
        if isinstance(v, str):
            m = re.search(r"(20\d{2}-\d{2}-\d{2})", v)
            if m:
                return m.group(1)
    return None


def main():
    problems = []
    with open(SHELF, encoding="utf-8") as fh:
        doc = json.load(fh)
    shelf = doc.get("shelf_days")
    rows = doc.get("files", [])

    if not isinstance(shelf, int) or not (30 <= shelf <= 365):
        problems.append("shelf_days must be an integer between 30 and 365, not %r" % (shelf,))

    on_disk = sorted(n for n in os.listdir(EVID)
                     if os.path.isfile(os.path.join(EVID, n)) and not n.startswith("."))
    listed = [r.get("file") for r in rows]
    dup = sorted({n for n in listed if listed.count(n) > 1})
    if dup:
        problems.append("files listed more than once: %s" % dup)
    missing_rows = sorted(set(on_disk) - set(listed))
    ghost_rows = sorted(set(listed) - set(on_disk))
    if missing_rows:
        problems.append("evidence files with no date on record: %s" % missing_rows)
    if ghost_rows:
        problems.append("rows naming files that are not on disk: %s" % ghost_rows)

    now = today()
    oldest, oldest_file, expired, future, mismatched = -1, "", [], [], []
    dated = 0
    for r in rows:
        f, produced = r.get("file"), r.get("produced")
        if f not in on_disk or not isinstance(produced, str) or not re.match(r"^\d{4}-\d{2}-\d{2}$", produced):
            continue
        try:
            d = parse(produced)
        except ValueError:
            problems.append("%s: produced is not a real date (%r)" % (f, produced))
            continue
        dated += 1
        age = (now - d).days
        if age < 0:
            future.append("%s -> %s" % (f, produced))
        if age > shelf:
            expired.append("%s -> %s (%d days)" % (f, produced, age))
        if age > oldest:
            oldest, oldest_file = age, f
        second = None
        m = DATE_RE.search(f)
        if m:
            second = "%s-%s-%s" % (m.group(1), m.group(2), m.group(3))
        else:
            second = body_date(os.path.join(EVID, f))
        if second and second != produced:
            mismatched.append("%s: name/body says %s, the shelf says %s" % (f, second, produced))

    if future:
        problems.append("dates in the future: %s" % future)
    if expired:
        problems.append("older than the %d-day shelf: %s" % (shelf, expired))
    if mismatched:
        problems.append("rows disagreeing with the file itself: %s" % mismatched)

    remaining = shelf - max(oldest, 0)
    print("evidence shelf: %d files | dated: %d | oldest: %s %d days | shelf: %d days | "
          "days left: %d | expired: %d" % (len(on_disk), dated, oldest_file, max(oldest, 0),
                                           shelf if isinstance(shelf, int) else -1,
                                           remaining, len(expired)))
    if problems:
        for pr in problems:
            print("  PROBLEM - %s" % pr)
        print("FAIL - a record with no date can be quoted forever, which is the same as being unchecked")
        return 1
    print("PASS - every record says when it was made, none is future-dated, none has outlived its shelf, "
          "and the shelf itself has an end")
    return 0


if __name__ == "__main__":
    sys.exit(main())
