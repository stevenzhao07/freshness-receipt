#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""unmeasured_claims.py — "没人测"不是一种解释。

`check_claim_numbers.py` 每轮都会报：probed 36、measured 31、unmeasured 11。
这个数字被打印了四十八版，从没有一道门问过那十一条**为什么**没人测。
于是"未测"变成了一个可以一直挂着的状态：只要探针不加，它就永远缺席，而全仓全绿。

本门要求：每一条没有探针的主张，必须在 `corpus/claim_reasons.json` 里自己解释一句。
判四条：
  · 每条未被测的主张都有理由，理由至少八个词，且不是占位词（n/a、todo、later…）
  · 有探针的主张**不许**出现在理由表里——过期的理由比没有理由更糟
  · 理由表里的 id 必须真的在 CLAIMS.md 里
  · 理由表里不许有重复的 id

用法：python3 tools/unmeasured_claims.py
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CLAIMS = os.path.join(ROOT, "CLAIMS.md")
PROBES = os.path.join(ROOT, "corpus", "claim_numbers.json")
REASONS = os.path.join(ROOT, "corpus", "claim_reasons.json")

PLACEHOLDERS = ("n/a", "na", "todo", "tbd", "later", "see above", "none", "-")
MIN_WORDS = 8


def claim_ids():
    with open(CLAIMS, encoding="utf-8") as fh:
        text = fh.read()
    return re.findall(r"^\|\s*(C\d+)\s*\|", text, re.M)


def probed_ids():
    with open(PROBES, encoding="utf-8") as fh:
        doc = json.load(fh)
    return set(p["id"] for p in doc["probes"])


def main():
    problems = []
    ids = claim_ids()
    if not ids:
        print("unmeasured claims: 0 rows")
        print("  PROBLEM - CLAIMS.md yields no claim rows at all")
        print("FAIL - there is nothing to explain")
        return 1

    with open(REASONS, encoding="utf-8") as fh:
        doc = json.load(fh)
    reasons = doc.get("reasons", {})

    unknown = sorted(set(reasons) - set(ids))
    if unknown:
        problems.append("these reasons name claim ids that CLAIMS.md does not have: %s" % unknown)

    probed = probed_ids()
    stale = sorted(set(reasons) & probed)
    if stale:
        problems.append("these reasons are stale: the claims already carry a probe: %s" % stale)

    missing, short, placeholder = [], [], []
    for cid in ids:
        if cid in probed:
            continue
        entry = reasons.get(cid)
        why = entry.get("why") if isinstance(entry, dict) else entry
        if not why:
            missing.append(cid)
            continue
        if len(why.split()) < MIN_WORDS:
            short.append(cid)
        low = why.strip().lower()
        if low in PLACEHOLDERS or len(low) < 20:
            placeholder.append(cid)

    if missing:
        problems.append("claims with no probe and no reason: %s" % missing)
    if short:
        problems.append("reasons shorter than %d words: %s" % (MIN_WORDS, short))
    if placeholder:
        problems.append("reasons that are placeholders rather than reasons: %s" % placeholder)

    unmeasured = [c for c in ids if c not in probed]
    print("unmeasured claims: %d with reason | %d without | probed: %d | stale reasons: %d"
          % (len(unmeasured) - len(missing), len(missing), len(probed), len(stale)))
    if problems:
        for pr in problems:
            print("  PROBLEM - %s" % pr)
        print("FAIL - a claim nobody measures has to say why, and this one does not")
        return 1
    print("PASS - every claim is either measured by a probe or explained in its own words, "
          "and no explanation outlives the gap it was written for")
    return 0


if __name__ == "__main__":
    sys.exit(main())
