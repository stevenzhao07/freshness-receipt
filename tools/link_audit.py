#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""link_audit.py — 页面之间的链接也是主张，断掉的那一根没人查。

check_docs 只走一个方向：每个页面必须在 docs/README.md 的索引里。它不问索引里的每一条
是否还指向一个真页面，也不问页面与页面之间互相指的那些相对链接是否还落地。于是把一个
页面挪个位置、改个名，索引仍写着旧路径——读者点进去是空的，而所有门都绿。

本门走全仓：每一份 .md 里的每一个相对链接，都必须解析到一个在盘上真实存在的东西。
  · 指向本仓自己的 github blob/tree 绝对链接同样算内部链接——它们是"这个页面在本仓哪个位置"
    的另一种写法，改名之后一样会指空；
  · 其余 http/https/mailto 外链不计入（外链的可达性是 evidence/linkcheck 那本账）；
  · 纯锚点（#开头）不计入；
  · 围栏代码块与行内反引号里的内容不算链接——示例代码不是链接。
下限：内部链接少于 MIN_INTERNAL 条就不算通过，0/0 与满仓好链接长得一样。

用法：python3 tools/link_audit.py
退出码 0 = 每条相对链接都落地，且链接数量过得了下限。
"""
import os, re, sys
from urllib.parse import unquote

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MIN_INTERNAL = 30
SKIP_DIRS = {".git", "__pycache__", ".idea", ".vscode"}
FENCE = re.compile(r"^```.*?^```", re.S | re.M)
INLINE = re.compile(r"`[^`]*`")
LINK = re.compile(r"\]\(([^)]*)\)")
EXTERNAL = ("http://", "https://", "mailto:", "tel:", "ftp:", "//")
SELF_BLOB = re.compile(r"^https?://github\.com/stevenzhao07/freshness-receipt/(?:blob|raw|tree)/main/([^?#]*)")


def pages():
    out = []
    for base, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for f in files:
            if f.endswith(".md"):
                out.append(os.path.join(base, f))
    return sorted(out)


def targets(text):
    text = FENCE.sub("\n", text)
    text = INLINE.sub("``", text)
    for m in LINK.finditer(text):
        t = m.group(1).strip()
        if t.startswith("<") and ">" in t:
            t = t[1:t.index(">")]
        t = t.split('"')[0].strip()
        if not t:
            continue
        yield t


def main():
    internal = external = anchor = 0
    broken = []
    for page in pages():
        rel = os.path.relpath(page, ROOT).replace("\\", "/")
        with open(page, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
        for t in targets(text):
            low = t.lower()
            m = SELF_BLOB.match(t)
            if m:
                path = unquote(m.group(1))
                internal += 1
                full = os.path.normpath(os.path.join(ROOT, path.lstrip("/")))
                if not full.startswith(ROOT):
                    broken.append((rel, t, "outside the repository"))
                elif not os.path.exists(full):
                    broken.append((rel, t, "no such file"))
                continue
            if low.startswith(EXTERNAL):
                external += 1
                continue
            if t.startswith("#"):
                anchor += 1
                continue
            path = unquote(t.split("#")[0].split("?")[0])
            if not path:
                anchor += 1
                continue
            internal += 1
            base = ROOT if path.startswith("/") else os.path.dirname(page)
            full = os.path.normpath(os.path.join(base, path.lstrip("/")))
            if not full.startswith(ROOT):
                broken.append((rel, t, "outside the repository"))
            elif not os.path.exists(full):
                broken.append((rel, t, "no such file"))
    for rel, t, why in broken:
        print("BROKEN %s -> %s (%s)" % (rel, t, why))
    print("links: %d internal | %d external (not audited here) | %d anchor-only | %d broken"
          % (internal, external, anchor, len(broken)))
    if internal < MIN_INTERNAL:
        print("\nFAIL - only %d internal link(s); below the floor of %d, so 'nothing broken' could just mean"
              " 'nothing linked'" % (internal, MIN_INTERNAL))
        return 1
    if broken:
        print("\nFAIL - %d relative link(s) point at nothing; a reader who follows one lands on a 404,"
              " and every gate above stayed green" % len(broken))
        return 1
    print("\nPASS - every relative link in every page resolves to something that exists;"
          " the pages index each other, and no index entry is a dead end")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except BrokenPipeError:
        os._exit(0)
