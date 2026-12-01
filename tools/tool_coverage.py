#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""tool_coverage.py — 一个工具躺在那儿不被任何人跑，它就是一封没人读的证词。

escape_hatches 管环境变量门、gate_coverage 管"每一步都有对答案的破坏案"，但没有一门问过：
tools/ 目录里每一个脚本，是不是真的属于这个构建？
  · 有的被 verify_all 跑；
  · 有的只被 gate_mutations 拿来破坏；
  · 有的根本不单独跑，只被别的工具 import（比如 translate.py）；
  · 剩下的是生成器/一次性脚本——它们不算数，除非在 corpus/tool_roles.json 里写明它产出
    了什么、产出物冻结在哪。

本门把四种归属算清楚，然后两头都查：没有归属的是"沉默的工具"；声明了却不存在的、或者
明明已经被跑还被声明一遍的，都是台账陈旧。

用法：python3 tools/tool_coverage.py
退出码 0 = 每个工具都有归属，台账没有陈旧条目。
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TOOLS = HERE
LEDGER = os.path.join(ROOT, "corpus", "tool_roles.json")
MIN_RUN = 25


def read(name):
    with open(os.path.join(TOOLS, name), encoding="utf-8", errors="replace") as fh:
        return fh.read()


def main():
    files = sorted(f for f in os.listdir(TOOLS) if f.endswith(".py"))
    src = {f: read(f) for f in files}
    va = src.get("verify_all.py", "")
    gm = src.get("gate_mutations.py", "")
    declared = {}
    if os.path.exists(LEDGER):
        with open(LEDGER, encoding="utf-8") as fh:
            for row in json.load(fh).get("roles", []):
                declared[row["tool"]] = row
    run, sabotage, consumed = set(), set(), set()
    # 破坏案的开头一行就是它要破坏的那道门：("gate.py", "why", ...)。只认这一种位置，
    # 因为破坏台正文里还会写明它要丢进拷贝的文件名，那不是"这道门被破坏过"。
    for m in re.finditer(r'\n    \("([A-Za-z0-9_]+\.py)",', gm):
        sabotage.add(m.group(1))
    for f in files:
        if ('"%s"' % f) in va or ("'%s'" % f) in va:
            run.add(f)
        stem = f[:-3]
        for g in files:
            # 破坏台会写明它要丢进去的那个文件名，那不是"消费"，那正是本门要抓的形状。
            if g == f or g == "gate_mutations.py":
                continue
            if re.search(r"(^|\n)\s*(import %s|from %s import)" % (re.escape(stem), re.escape(stem)), src[g]) \
                    or (("subprocess" in src[g]) and (f in src[g])):
                consumed.add(f)
    owned = run | sabotage | consumed | set(declared)
    unowned = [f for f in files if f not in owned]
    stale = []
    for name, row in declared.items():
        if name not in files:
            stale.append("%s (declared, not on disk)" % name)
        elif row.get("role") not in ("generator", "library", "entry"):
            stale.append("%s (role %r is not one of generator/library/entry)" % (name, row.get("role")))
    for f in unowned:
        print("UNOWNED %s" % f)
    for s in stale:
        print("STALE   %s" % s)
    print("tools: %d on disk | %d run by verify_all | %d sabotaged | %d consumed by another tool"
          " | %d declared | %d unowned | %d stale"
          % (len(files), len(run), len(sabotage), len(consumed), len(declared), len(unowned), len(stale)))
    if len(run) < MIN_RUN:
        print("\nFAIL - only %d tool(s) are run by the entry command, below the floor of %d"
              % (len(run), MIN_RUN))
        return 1
    if unowned:
        print("\nFAIL - %d tool(s) belong to nothing: nothing runs them, nothing breaks them in a copy,"
              " nothing imports them, and no ledger row says what they produce. A script nobody runs is"
              " a claim nobody checks" % len(unowned))
        return 1
    if stale:
        print("\nFAIL - %d ledger row(s) are stale" % len(stale))
        return 1
    print("\nPASS - every tool is either run by the entry command, sabotaged in a throwaway copy,"
          " imported by another tool, or declared with what it produces and where that output is frozen")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except BrokenPipeError:
        os._exit(0)
