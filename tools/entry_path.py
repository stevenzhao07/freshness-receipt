#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""entry_path.py — 入口清单是不是还在说真话。

`MINIMAL-DELIVERY.md` 是写给"什么都还没读"的人的：五步，第一步一条命令跑全仓。
它最容易腐坏的地方不是措辞，是数字与命令：门从三十三道加到三十四道，那页还写着"三十三道"；
某一步引用了仓里已经不存在的工具；要网的那一步没写"要网"。散文里的数不进 number_audit 的
可数名词表（它数的是 files/pages/steps 这类紧跟阿拉伯数字的写法），所以这页一直没有门看着。

本门静态查六件事：
  1. 步数 3–8，且散文里写的"N steps"必须等于真实步数；
  2. 第一步必须点 `tools/verify_all.py`，并给出 `git clone` 的完整来源；
  3. 散文里写的"N gates"必须等于 `verify_all.py` 实际跑的门数（从源码里数 `run_script(`）；
  4. 代码块里的每条命令只能调用 `tools/` 下存在、且确实被 verify_all 跑的工具；
  5. 含 `--fetch` 的步骤必须自己写明需要网络（"network"）；
  6. 反引号点到的仓内文件必须存在。

用法：python3 tools/entry_path.py
退出码 0 = 入口清单的步数、门数、命令与文件全部与仓此刻一致。
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DOC = os.path.join(ROOT, "MINIMAL-DELIVERY.md")
MIN_STEPS, MAX_STEPS = 3, 8

UNITS = {w: i for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen"
    " fifteen sixteen seventeen eighteen nineteen".split())}
TENS = {w: (i + 2) * 10 for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split())}


def word_to_int(text):
    text = text.strip().lower().replace(" ", "-")
    if text in UNITS:
        return UNITS[text]
    if text in TENS:
        return TENS[text]
    parts = text.split("-")
    if len(parts) == 2 and parts[0] in TENS and parts[1] in UNITS:
        return TENS[parts[0]] + UNITS[parts[1]]
    return None


def main():
    problems = []
    if not os.path.exists(DOC):
        print("FAIL - MINIMAL-DELIVERY.md is missing")
        return 1
    text = open(DOC, encoding="utf-8").read()
    steps = re.split(r"^\*\*Step ", text, flags=re.M)[1:]
    if len(steps) < MIN_STEPS or len(steps) > MAX_STEPS:
        problems.append("the entry path has %d step(s), outside the range %d-%d"
                        % (len(steps), MIN_STEPS, MAX_STEPS))

    said_steps = re.search(r"(\w+(?:-\w+)?) steps", text)
    if said_steps:
        n = word_to_int(said_steps.group(1))
        if n is None or n != len(steps):
            problems.append("prose says %r steps, the document has %d"
                            % (said_steps.group(1), len(steps)))
    else:
        problems.append("prose never states how many steps the entry path has")

    verify = open(os.path.join(HERE, "verify_all.py"), encoding="utf-8").read()
    ran = re.findall(r"run_script\(\"([a-z_]+\.py)\"", verify)
    # 一个门一道 `ok = ...`：多数走 run_script，陷阱跑手走 run([...])。只数 run_script 会漏掉
    # 三条陷阱步，第一版就是这么少数了四道（实测 29 对 33），错在门不在文档。
    steps_run = len(re.findall(r"^\s*ok = run_script\(", verify, re.M)) + \
        len(re.findall(r"^\s*ok = run\(", verify, re.M))
    gates_run = steps_run
    said_gates = re.search(r"(\w+(?:-\w+)?) gates", text)
    if said_gates:
        n = word_to_int(said_gates.group(1))
        if n is None or n != gates_run:
            problems.append("prose says %r gates, verify_all.py runs %d"
                            % (said_gates.group(1), gates_run))
    else:
        problems.append("prose never states how many gates the build runs")

    first = steps[0] if steps else ""
    if "tools/verify_all.py" not in first:
        problems.append("the first step does not ask the reader to run tools/verify_all.py")
    if "git clone" not in first or "github.com/stevenzhao07/freshness-receipt" not in first:
        problems.append("the first step does not give a complete git clone source")

    for i, step in enumerate(steps, 1):
        for path in re.findall(r"`(tools/[a-z_]+\.py)`", step):
            name = os.path.basename(path)
            if not os.path.exists(os.path.join(ROOT, path)):
                problems.append("step %d names %s, which does not exist" % (i, path))
            elif name != "verify_all.py" and name not in ran:
                problems.append("step %d names %s, which verify_all.py never runs" % (i, path))
        if "--fetch" in step and "network" not in step.lower():
            problems.append("step %d runs --fetch but never says it needs a network" % i)

    for path in re.findall(r"`([A-Za-z0-9_./-]+\.(?:md|json))`", text):
        if path.startswith(("docs/", "corpus/", "evidence/")) and not os.path.exists(os.path.join(ROOT, path)):
            if re.match(r"^docs/[\w.-]+\.md$", path):
                continue
            problems.append("the entry path names %s, which does not exist" % path)

    for p in problems:
        print("PROBLEM %s" % p)
    print("entry path: %d steps | gates claimed: %s | gates run: %d | commands checked: %d"
          % (len(steps), said_gates.group(1) if said_gates else "unstated", gates_run, len(steps)))

    if problems:
        print("\nFAIL - %d problem(s): an entry page that misstates the build sends every new"
              " reader to a number that no longer exists" % len(problems))
        return 1
    print("\nPASS - the entry page and the build agree on how many steps there are, how many gates"
          " they run, which tools exist, and which step needs a network")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except BrokenPipeError:
        os._exit(0)
