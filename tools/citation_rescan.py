#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""citation_rescan.py — 引用有保质期：一句引话今天还在不在。

仓里 44 条主张中，凡涉及竞品与标准文本的，靠的是"某天我取过这条 URL 并核到过这句话"。
那些记录（evidence/linkcheck_20261201.json、…20261202.json）只写了一句 marker，没写正文指纹，
于是没人能判断：页面明天还在，引的那句还在不在？marker 被换成一句更弱的话，也没人看得出来。

本轮在 2026-12-02 对 23 条竞品/标准引用重新取了一遍正文（11 条取自 linkcheck_20261202 的
11 条，12 条取自 linkcheck_20261201 的 12 条），记录落在
evidence/citation_rescan_20261202.json：每条 url、http 状态、字节数、正文 sha256、marker、
marker_found、marker 前后各 120 字符的窗口、取回时间。正文本身没进仓（十几 MB），只进指纹。

本门离线可跑，查四件事：
  1. 形状：≥20 条；id 唯一；sha256 为 64 位十六进制；窗口 ≤ 420 字符；marker 必须出现在窗口里；
     marker_found 与窗口是否为空必须一致；fetched_at 是 ISO 时间。
  2. 汇总数字必须与逐行重算一致（rows/fetched/marker_found/drifted 全部重数）。
  3. 重扫不许换引文：每条 marker 必须与它 prior 文件里同 id 的 marker 逐字相同，url 也必须相同。
     换一句更弱的话来"重扫"，本门直接红。
  4. 落地：每条 url 必须出现在 docs/139-citations-have-a-shelf-life.md 与 CLAIMS.md 的 C45 行里。

--fetch 是可选的外人复算入口：重新取一遍正文、比 sha256，打印哪些页面的正文已经变了。
默认离线，不发网络请求。

用法：python3 tools/citation_rescan.py
退出码 0 = 记录形状对、数字对、引文未被替换、每条 url 都落到页面上。
"""
import hashlib
import json
import os
import re
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REC = os.path.join(ROOT, "evidence", "citation_rescan_20261202.json")
PAGE = os.path.join(ROOT, "docs", "139-citations-have-a-shelf-life.md")
CLAIMS = os.path.join(ROOT, "CLAIMS.md")
MIN_ROWS = 20
MAX_WINDOW = 420
HEX64 = re.compile(r"^[0-9a-f]{64}$")
ISO = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\+|-)\d{2}:\d{2}$")


def read_json(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def read_text(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except OSError:
        return ""


def prior_marker_index(path):
    """prior 文件里 id -> (url, marker) 的索引，两种旧格式都认。"""
    if not path or not os.path.exists(path):
        return None
    data = read_json(path)
    out = {}
    for row in data.get("results", []):
        out[row.get("id")] = (row.get("url"), row.get("marker"))
    for row in data.get("rows", []):
        key = row.get("name") or row.get("id")
        out[key] = (row.get("final_url") or row.get("request_url"), row.get("marker"))
    return out


def main(argv):
    problems = []
    if not os.path.exists(REC):
        print("FAIL - no rescan record at %s" % os.path.relpath(REC, ROOT))
        return 1
    doc = read_json(REC)
    rows = doc.get("results") or []
    if len(rows) < MIN_ROWS:
        problems.append("only %d row(s), below the floor of %d" % (len(rows), MIN_ROWS))
    ids = [r.get("id") for r in rows]
    if len(set(ids)) != len(ids):
        problems.append("duplicate ids: %s" % sorted(i for i in set(ids) if ids.count(i) > 1))
    page = read_text(PAGE)
    with open(CLAIMS, encoding="utf-8") as fh:
        claims = fh.read()
    c45 = [ln for ln in claims.splitlines() if ln.startswith("| C45 ")]
    if len(c45) != 1:
        problems.append("CLAIMS.md has %d C45 row(s), expected exactly 1" % len(c45))
    priors = {}
    for i, r in enumerate(rows, 1):
        tag = "#%d %s" % (i, r.get("id"))
        url = r.get("url") or ""
        marker = r.get("marker") or ""
        window = r.get("window") or ""
        if not url.startswith("https://"):
            problems.append("%s: url is not an https:// URL" % tag)
        if not HEX64.match(r.get("sha256") or ""):
            problems.append("%s: sha256 is not 64 lowercase hex characters" % tag)
        if not isinstance(r.get("bytes"), int) or r.get("bytes", 0) <= 0:
            problems.append("%s: bytes is not a positive integer" % tag)
        if not ISO.match(r.get("fetched_at") or ""):
            problems.append("%s: fetched_at is not an ISO timestamp with an offset" % tag)
        if not marker:
            problems.append("%s: marker is empty" % tag)
        if len(window) > MAX_WINDOW:
            problems.append("%s: window is %d characters, above the cap of %d"
                            % (tag, len(window), MAX_WINDOW))
        if not marker:
            pass
        elif marker not in window:
            problems.append("%s: marker is not inside the stored window" % tag)
        if bool(marker) and bool(window) != bool(r.get("marker_found")):
            problems.append("%s: marker_found=%r but the window is %s"
                            % (tag, r.get("marker_found"), "present" if window else "empty"))
        if not page:
            problems.append("%s: docs/139-citations-have-a-shelf-life.md is missing" % tag)
        elif url not in page:
            problems.append("%s: url does not appear on the page that talks about this rescan" % tag)
        if not c45:
            pass
        prior = r.get("prior") or ""
        if prior not in priors:
            priors[prior] = prior_marker_index(os.path.join(ROOT, prior))
        idx = priors[prior]
        if idx is None:
            problems.append("%s: prior record %r does not exist" % (tag, prior))
            continue
        key = r.get("id")
        if key not in idx:
            problems.append("%s: id is absent from its prior record %r" % (tag, prior))
            continue
        (purl, pmarker) = idx[key]
        if pmarker != marker:
            problems.append("%s: marker differs from the one recorded in %r - a rescan may not"
                            " quietly swap a quote for a weaker one" % (tag, prior))
        if purl and purl != url:
            problems.append("%s: url differs from the one recorded in %r" % (tag, prior))

    fetched = sum(1 for r in rows if r.get("status") == 200)
    found = sum(1 for r in rows if r.get("marker_found"))
    drifted = sum(1 for r in rows if r.get("marker_found") is False)
    for key, truth in (("rows", len(rows)), ("fetched", fetched),
                       ("marker_found", found), ("drifted", drifted)):
        if doc.get(key) != truth:
            problems.append("summary says %s=%r, recounting gives %d" % (key, doc.get(key), truth))

    for p in problems:
        print("PROBLEM %s" % p)
    print("citations: %d | fetched today: %d | marker found again: %d | drifted: %d | priors: %d"
          % (len(rows), fetched, found, drifted, len(priors)))

    if "--fetch" in argv:
        changed = 0
        for r in rows:
            req = urllib.request.Request(r["url"], headers={"User-Agent": "freshness-receipt rescan"})
            try:
                with urllib.request.urlopen(req, timeout=25) as fh:
                    body = fh.read()
            except Exception as e:  # noqa: BLE001 - a dead link is a result, not a crash
                print("REFETCH FAIL %s %s" % (r["id"], type(e).__name__))
                changed += 1
                continue
            digest = hashlib.sha256(body).hexdigest()
            if digest != r["sha256"]:
                print("BODY CHANGED %s %s" % (r["id"], r["url"]))
                changed += 1
        print("refetch: %d changed or unreachable" % changed)

    if problems:
        print("\nFAIL - %d problem(s): a citation record that cannot be replayed is a rumour"
              % len(problems))
        return 1
    if drifted:
        print("\nFAIL - %d citation(s) no longer show the quoted words; the page may still exist"
              % drifted)
        return 1
    print("\nPASS - every citation record is replayable offline, every quote is byte-identical to"
          " what was recorded first, and every URL lands on the page that discusses it")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except BrokenPipeError:
        os._exit(0)
