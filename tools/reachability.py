#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""reachability.py — 页面存在不等于页面找得到。

link_audit 问"每根链接是否落地"，check_docs 问"每个页面是否被索引提到"。三门都绿，
仍然可以有这样一个仓：67 个页面躺在盘上，从 README 出发顺链接走，一个也到不了——
读者只有主页，主页上全是表格里的路径字符串，没有一个能点。

本门只问一件事：从 README.md 出发，顺着真实的内部链接走，能不能走到每一份 .md。
  · 内部链接 = 相对链接 + 指向本仓自己的 github blob/raw/tree 链接；
  · 外链、纯锚点、代码块里的示例不算通路；
  · 不设豁免名单：一个页面若确实不该被链到，那它也不该是一个页面。

用法：python3 tools/reachability.py
退出码 0 = 每一份 .md 都能从 README.md 顺链接走到。
"""
import os, re, sys
from urllib.parse import unquote

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SKIP_DIRS = {".git", "__pycache__", ".idea", ".vscode"}
FENCE = re.compile(r"^```.*?^```", re.S | re.M)
INLINE = re.compile(r"`[^`]*`")
LINK = re.compile(r"\]\(([^)]*)\)")
EXTERNAL = ("http://", "https://", "mailto:", "tel:", "ftp:", "//")
SELF = re.compile(r"^https?://github\.com/stevenzhao07/freshness-receipt/(?:blob|raw|tree)/main/([^?#]*)")


def rel(p):
    return os.path.relpath(p, ROOT).replace("\\", "/")


def pages():
    out = []
    for base, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for f in files:
            if f.endswith(".md"):
                out.append(os.path.join(base, f))
    return sorted(out)


def neighbours(page):
    with open(page, encoding="utf-8", errors="replace") as fh:
        text = fh.read()
    text = FENCE.sub("\n", text)
    text = INLINE.sub("``", text)
    out = []
    for m in LINK.finditer(text):
        t = m.group(1).strip()
        if t.startswith("<") and ">" in t:
            t = t[1:t.index(">")]
        t = t.split('"')[0].strip()
        if not t or t.startswith("#"):
            continue
        mo = SELF.match(t)
        if mo:
            path = unquote(mo.group(1))
            full = os.path.normpath(os.path.join(ROOT, path.lstrip("/")))
        elif t.lower().startswith(EXTERNAL):
            continue
        else:
            path = unquote(t.split("#")[0].split("?")[0])
            base = ROOT if path.startswith("/") else os.path.dirname(page)
            full = os.path.normpath(os.path.join(base, path.lstrip("/")))
        if full.startswith(ROOT) and os.path.exists(full) and full.endswith(".md"):
            out.append(full)
    return out


def main():
    P = pages()
    if not P:
        print("pages: 0\n\nFAIL - no pages at all")
        return 1
    seen = set()
    start = os.path.join(ROOT, "README.md")
    todo = [start] if os.path.exists(start) else []
    seen = set(todo)
    while todo:
        cur = todo.pop()
        for nxt in neighbours(cur):
            if nxt not in seen:
                seen.add(nxt)
                todo.append(nxt)
    orphans = sorted(rel(p) for p in P if p not in seen)
    for p in orphans:
        print("ORPHAN %s" % p)
    print("pages: %d | reachable from README.md: %d | orphans: %d"
          % (len(P), len(seen), len(orphans)))
    if len(seen) <= 1:
        print("\nFAIL - nothing is reachable: the front page links to nothing, so every other page"
              " is a document nobody can find by reading")
        return 1
    if orphans:
        print("\nFAIL - %d page(s) cannot be reached from README.md by following links; they exist,"
              " they are hashed, and a reader has no way to arrive at them" % len(orphans))
        return 1
    print("\nPASS - every page in the repository is reachable from README.md by following links;"
          " the tree is navigable, not merely present")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except BrokenPipeError:
        os._exit(0)
