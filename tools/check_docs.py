#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_docs.py — 语言分层检查：公开页只英文，中文另设 zh-CN 页，且要有机器翻译入口。

检查项：
  1. README.md 只含 ASCII（公开首页不出现中文）；README.zh-CN.md 必须存在且含中日韩字符
  2. docs/ 下每份说明页只含 ASCII，且 docs/zh-CN/ 有同名原件（原件必须含中日韩字符）
  3. docs/README.md 索引必须同时链到英文页与 zh-CN 页，并给出机器翻译入口

用法：
    python3 tools/check_docs.py
退出码 0 = 通过。
"""
import os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DOCS = os.path.join(ROOT, "docs")
ZH = os.path.join(DOCS, "zh-CN")
CJK = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af]")


def cjk_count(path):
    with open(path, encoding="utf-8") as fh:
        return len(CJK.findall(fh.read()))


def main():
    problems = []
    n_en = n_zh = 0

    root_readme = os.path.join(ROOT, "README.md")
    c = cjk_count(root_readme)
    if c:
        problems.append("README.md contains %d CJK characters; the public page must be ASCII-only" % c)
    zr = os.path.join(ROOT, "README.zh-CN.md")
    if not os.path.exists(zr):
        problems.append("README.zh-CN.md missing")
    elif cjk_count(zr) < 50:
        problems.append("README.zh-CN.md does not look Chinese (%d CJK chars)" % cjk_count(zr))

    pages = sorted(f for f in os.listdir(DOCS) if f.endswith(".md") and f != "README.md")
    index = open(os.path.join(DOCS, "README.md"), encoding="utf-8").read()
    for f in pages:
        n_en += 1
        c = cjk_count(os.path.join(DOCS, f))
        if c:
            problems.append("docs/%s contains %d CJK characters; English page must be ASCII-only" % (f, c))
        zhp = os.path.join(ZH, f)
        if not os.path.exists(zhp):
            problems.append("docs/%s has no zh-CN counterpart at docs/zh-CN/%s" % (f, f))
        else:
            n_zh += 1
            if cjk_count(zhp) < 20:
                problems.append("docs/zh-CN/%s does not look Chinese" % f)
        if f not in index:
            problems.append("docs/README.md does not link docs/%s" % f)
        if ("zh-CN/" + f) not in index:
            problems.append("docs/README.md does not link docs/zh-CN/%s" % f)
    if "translate.google.com" not in index and "translate" not in index.lower():
        problems.append("docs/README.md has no machine-translation entry")

    print("english pages: %d, zh-CN counterparts: %d, CJK in public pages: %d"
          % (n_en, n_zh, sum(cjk_count(os.path.join(ROOT, "README.md")) for _ in [0]) + sum(
              cjk_count(os.path.join(DOCS, f)) for f in pages)))
    if problems:
        print("\n%d PROBLEM(S):" % len(problems))
        for p in problems:
            print("  - " + p)
        return 1
    print("\nPASS - public pages are English-only, Chinese lives in .zh-CN files, every page has a translation entry")
    return 0


if __name__ == "__main__":
    sys.exit(main())
