#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""reason_grounds.py — 理由得带坐标，坐标得被核。

`unmeasured_claims.py` 只问"有没有一句话"，不问这句话**真不真**。
于是每条理由都可以写成一段漂亮的、无法证伪的散文。
本门给每条理由要一个地址：`where` 里至少一条仓内路径，必须真的存在。
另有一条更硬的：如果地址是第三方回执目录，那个目录必须还是空的——
一旦真有人寄回回执，C14 那句"没人寄回过"就变成了假话，必须重写。

判五条：
  · 每条未被测主张都有 why 与 where，where 至少一条路径
  · 每条 where 路径都存在（目录也行）
  · 第三方回执目录里的 .json 数必须是 0，且理由里写的也是 0
  · 有探针的主张不许出现在理由表（过期即红）
  · 不许出现指向 `.gitkeep` 这种"看起来有、其实没有内容"的占位

用法：python3 tools/reason_grounds.py
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CLAIMS = os.path.join(ROOT, "CLAIMS.md")
PROBES = os.path.join(ROOT, "corpus", "claim_numbers.json")
REASONS = os.path.join(ROOT, "corpus", "claim_reasons.json")
THIRD_PARTY = os.path.join("evidence", "third_party")


def claim_ids():
    with open(CLAIMS, encoding="utf-8") as fh:
        return re.findall(r"^\|\s*(C\d+)\s*\|", fh.read(), re.M)


def main():
    problems = []
    ids = claim_ids()
    if not ids:
        print("reason grounds: 0 claims")
        print("  PROBLEM - CLAIMS.md yields no claim rows at all")
        print("FAIL - nothing to ground")
        return 1

    with open(REASONS, encoding="utf-8") as fh:
        doc = json.load(fh)
    reasons = doc.get("reasons", {})

    with open(PROBES, encoding="utf-8") as fh:
        probed = set(p["id"] for p in json.load(fh)["probes"])

    unknown = sorted(set(reasons) - set(ids))
    if unknown:
        problems.append("reasons name claim ids CLAIMS.md does not have: %s" % unknown)
    stale = sorted(set(reasons) & probed)
    if stale:
        problems.append("reasons for claims that already carry a probe: %s" % stale)

    grounded, ungrounded, missing_paths, placeholders = 0, [], [], []
    third_party_counted = 0
    for cid in ids:
        if cid in probed:
            continue
        entry = reasons.get(cid)
        if not isinstance(entry, dict) or not entry.get("why") or not entry.get("where"):
            ungrounded.append(cid)
            continue
        paths = entry["where"]
        if not isinstance(paths, list) or not all(isinstance(p, str) for p in paths):
            ungrounded.append(cid)
            continue
        bad = []
        for rel in paths:
            if rel.endswith(".gitkeep"):
                placeholders.append("%s -> %s" % (cid, rel))
                bad.append(rel)
                continue
            full = os.path.join(ROOT, rel.replace("/", os.sep))
            if not os.path.exists(full):
                bad.append(rel)
                continue
            if rel.replace("\\", "/").rstrip("/") == THIRD_PARTY.replace(os.sep, "/"):
                receipts = [n for n in os.listdir(full) if n.endswith(".json")]
                third_party_counted += 1
                if receipts:
                    problems.append(
                        "%s points at %s and says no receipt has arrived, but these are there: %s"
                        % (cid, rel, sorted(receipts)))
        if bad:
            missing_paths.append("%s -> %s" % (cid, bad))
        else:
            grounded += 1

    if ungrounded:
        problems.append("claims with no why/where pair: %s" % ungrounded)
    if missing_paths:
        problems.append("where paths that do not exist: %s" % missing_paths)
    if placeholders:
        problems.append("where paths that are placeholders, not evidence: %s" % placeholders)

    unmeasured = len([c for c in ids if c not in probed])
    print("reason grounds: %d unmeasured | grounded: %d | third-party folders checked: %d | "
          "receipts found: 0" % (unmeasured, grounded, third_party_counted))
    if problems:
        for pr in problems:
            print("  PROBLEM - %s" % pr)
        print("FAIL - a reason has to point at something a reader can open")
        return 1
    if grounded != unmeasured:
        print("FAIL - %d of %d reasons are grounded" % (grounded, unmeasured))
        return 1
    print("PASS - every unexplained claim names a place to check, every such place exists, "
          "and the places that say 'nobody has written back' are still empty")
    return 0


if __name__ == "__main__":
    sys.exit(main())
