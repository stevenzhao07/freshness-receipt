#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""manifest_coverage.py — 清单只证明"列出的都对"，不证明"该列的都在"。

check_sums 按 SHA256SUMS 逐件重算哈希：清单里有、盘上没有，报 missing；哈希不符，报 mismatch。
但一个盘上有、清单里没有的文件，它连看都不会看一眼——那正是"自己人在盘上却没进清单"的
形状，第 26 版的 independent_pins 第一次跑出来过的就是这种东西。

本门走另一条路：从磁盘往清单方向数。
  · 盘上每个文件（跳过 .git、__pycache__、*.pyc、.DS_Store 与本清单自己）都必须在清单里；
  · 清单里每一条都必须在盘上（这条 check_sums 也查，这里再查一遍，因为两门各算各的账）。

用法：python3 tools/manifest_coverage.py
退出码 0 = 双向都平。
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SUMS = os.path.join(ROOT, "SHA256SUMS")
SKIP_DIRS = {".git", "__pycache__", ".idea", ".vscode"}
SKIP_SUFFIX = (".pyc", ".pyo", ".orig", ".rej")
SKIP_NAMES = {".DS_Store", "SHA256SUMS", "Thumbs.db"}


def listed():
    out = set()
    with open(SUMS, "rb") as fh:
        text = fh.read().decode("utf-8")
    for line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        if not line.strip():
            continue
        _, _, p = line.partition("  ")
        if not p:
            _, _, p = line.partition(" ")
        out.add(p.strip().replace("\\", "/"))
    return out


def on_disk():
    out = set()
    for base, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for f in files:
            if f in SKIP_NAMES or f.endswith(SKIP_SUFFIX):
                continue
            full = os.path.join(base, f)
            rel = os.path.relpath(full, ROOT).replace("\\", "/")
            out.add(rel)
    return out


def main():
    L = listed()
    D = on_disk()
    unlisted = sorted(D - L)
    absent = sorted(L - D)
    for p in unlisted:
        print("UNLISTED %s" % p)
    for p in absent[:10]:
        print("ABSENT   %s" % p)
    if len(absent) > 10:
        print("ABSENT   ... and %d more" % (len(absent) - 10))
    print("files: %d on disk | %d in manifest | %d unlisted | %d absent"
          % (len(D), len(L), len(unlisted), len(absent)))
    if not L or not D:
        print("\nFAIL - one side is empty: an empty manifest and an empty tree look the same")
        return 1
    if unlisted:
        print("\nFAIL - %d file(s) exist on disk but are not in the manifest, so their bytes are outside"
              " every check that reads the manifest" % len(unlisted))
        return 1
    if absent:
        print("\nFAIL - %d manifest entr(ies) point at files that are not there" % len(absent))
        return 1
    print("\nPASS - every file on disk is in the manifest and every manifest entry is on disk")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except BrokenPipeError:
        os._exit(0)
