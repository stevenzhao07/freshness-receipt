#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""evidence_coverage.py — 一份没人读的证据，是一张没人核过的收据。

check_evidence 只盯住那份被钉住的 receipt，其余 evidence/ 里的文件谁在读、谁在引，从来没问过。
实测：18 份里只有 3 份被任何工具打开，7 份在 README、CLAIMS 与 docs 里一次都没被提到——
包括两份已经被钉住 receipt 取代的旧自检记录。它们照样参与哈希、照样进清单，却没有任何一句话
依赖它们，也没有任何一句话否定它们。

本门给每份证据三种合法身份，两头都查：
  · 被工具读（工具源码里出现文件名）；
  · 被页面引用（README / CLAIMS / docs 里出现文件名）；
  · 在 corpus/evidence_roles.json 里声明身份（raw-input：别人产出的原始输入；outside-tool：
    由仓外那次运行消费的输入；superseded：被哪一份取代了）。
声明了却不存在、或声明了却其实已经被读/被引的，都是陈旧台账。

用法：python3 tools/evidence_coverage.py
退出码 0 = 每份证据都被读、被引、或声明清楚，且台账没有陈旧条目。
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
EVID = os.path.join(ROOT, "evidence")
LEDGER = os.path.join(ROOT, "corpus", "evidence_roles.json")
MIN_ANCHORED = 8


def read_text(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except OSError:
        return None


def tool_text():
    out = []
    for base, dirs, files in os.walk(os.path.join(ROOT, "tools")):
        dirs[:] = [d for d in dirs if d not in ("__pycache__",)]
        for f in files:
            # 破坏台正文里写着它要丢进拷贝的那个文件名，那不是"有人读"，那正是本门要抓的形状。
            if f.endswith(".py") and f != "gate_mutations.py":
                t = read_text(os.path.join(base, f))
                if t:
                    out.append(t)
    return "\n".join(out)


def page_text():
    out = []
    for rel in ("README.md", "CLAIMS.md"):
        p = os.path.join(ROOT, rel)
        t = read_text(p)
        if t:
            out.append(t)
    for base, dirs, files in os.walk(os.path.join(ROOT, "docs")):
        dirs[:] = [d for d in dirs if d not in ("__pycache__",)]
        for f in files:
            if f.endswith(".md"):
                t = read_text(os.path.join(base, f))
                if t:
                    out.append(t)
    return "\n".join(out)


def main():
    files = sorted(f for f in os.listdir(EVID)
                   if os.path.isfile(os.path.join(EVID, f)) and f != ".gitkeep")
    tools = tool_text()
    pages = page_text()
    declared = {}
    if os.path.exists(LEDGER):
        with open(LEDGER, encoding="utf-8") as fh:
            for row in json.load(fh).get("roles", []):
                declared[row["file"]] = row
    read_by, cited = set(), set()
    for f in files:
        if f in tools:
            read_by.add(f)
        if f in pages:
            cited.add(f)
    owned = read_by | cited | set(declared)
    orphan = [f for f in files if f not in owned]
    stale = []
    for name, row in declared.items():
        if name not in files:
            stale.append("%s (declared, not on disk)" % name)
            continue
        if name in read_by or name in cited:
            stale.append("%s (declared, but a tool or a page already accounts for it)" % name)
        if row.get("kind") not in ("raw-input", "outside-tool", "superseded"):
            stale.append("%s (kind %r is not one of raw-input/outside-tool/superseded)"
                         % (name, row.get("kind")))
    for f in orphan:
        print("ORPHAN %s" % f)
    for s in stale:
        print("STALE  %s" % s)
    print("evidence: %d files | %d read by a tool | %d cited in a page | %d declared | %d orphan | %d stale"
          % (len(files), len(read_by), len(cited), len(declared), len(orphan), len(stale)))
    if len(read_by) + len(cited) < MIN_ANCHORED:
        print("\nFAIL - only %d evidence file(s) are anchored by a tool or a page, below the floor of %d"
              % (len(read_by) + len(cited), MIN_ANCHORED))
        return 1
    if orphan:
        print("\nFAIL - %d evidence file(s) are read by nothing, cited by no page, and declared nowhere:"
              " they are hashed like facts and relied on by nobody" % len(orphan))
        return 1
    if stale:
        print("\nFAIL - %d ledger row(s) are stale" % len(stale))
        return 1
    print("\nPASS - every evidence file is read by a tool, cited by a page, or declared with what it is"
          " and what supersedes or consumes it")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except BrokenPipeError:
        os._exit(0)
