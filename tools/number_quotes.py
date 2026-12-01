#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""number_quotes.py — 没人引用的数字。

`check_claim_numbers.py` 管的是正向：每条主张说的数，工具得真的打出来。
反向从没人管：**工具打出来的数，有没有人引用**。
一道门测了半页，却没有任何主张、任何探针引用它——那不是测量，那是日志。

本门判五条：
  · 未被任何探针引用的门，必须在 `corpus/number_roles.json` 里说明为什么没人引用
  · 被引用的门不许出现在声明表里（过期声明即红）
  · 声明表里的门必须真的被 verify_all.py 跑过（凭空声明即红）
  · 声明的理由至少八个词
  · 被声明"不是数字"的门数不得超过门数的一半——过了这条线，声明就成了永不被人引用的办法

用法：python3 tools/number_quotes.py
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BUILD = os.path.join(ROOT, "tools", "verify_all.py")
PROBES = os.path.join(ROOT, "corpus", "claim_numbers.json")
ROLES = os.path.join(ROOT, "corpus", "number_roles.json")

MIN_WORDS = 8


def main():
    problems = []
    with open(BUILD, encoding="utf-8") as fh:
        gates = sorted(set(re.findall(r'run_script\("([^"]+)"', fh.read())))
    if not gates:
        print("number quotes: 0 gates")
        print("  PROBLEM - verify_all.py runs no script that could be quoted")
        print("FAIL - nothing to check")
        return 1

    with open(PROBES, encoding="utf-8") as fh:
        probes = json.load(fh)["probes"]
    quoted = {p["tool"] for p in probes if p.get("tool")}

    with open(ROLES, encoding="utf-8") as fh:
        roles = json.load(fh).get("silent", {})

    ghosts = sorted(set(roles) - set(gates))
    if ghosts:
        problems.append("declared silent but never run by the build: %s" % ghosts)
    stale = sorted(set(roles) & quoted)
    if stale:
        problems.append("declared silent but a probe already quotes it: %s" % stale)
    short = sorted(k for k, v in roles.items() if not isinstance(v, str) or len(v.split()) < MIN_WORDS)
    if short:
        problems.append("declarations shorter than %d words: %s" % (MIN_WORDS, short))

    silent = sorted(g for g in gates if g not in quoted)
    undeclared = [g for g in silent if g not in roles]
    if undeclared:
        problems.append("gates nobody quotes and nobody explains: %s" % undeclared)

    if len(roles) * 2 > len(gates):
        problems.append("%d of %d gates declared silent: past half, declaring has replaced quoting"
                        % (len(roles), len(gates)))

    print("number quotes: %d gates | quoted: %d | silent: %d | declared: %d | stale: %d | ghosts: %d"
          % (len(gates), len([g for g in gates if g in quoted]), len(silent), len(roles),
             len(stale), len(ghosts)))
    if problems:
        for pr in problems:
            print("  PROBLEM - %s" % pr)
        print("FAIL - a gate whose number nobody quotes is a log, not a measurement")
        return 1
    print("PASS - every gate's number is either quoted by a claim or explained, and the explanation "
          "has not become a way of never being quoted")
    return 0


if __name__ == "__main__":
    sys.exit(main())
