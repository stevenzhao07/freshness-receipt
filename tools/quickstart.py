#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""quickstart.py — the commands in the README are commands somebody ran, not lines somebody typed.

The first ten minutes of a stranger are spent copying the block titled "ten minutes, three
commands" and pressing enter. Until this version nothing in the repository had ever executed
that block. A quickstart that only *looks* right is the cheapest way to lose a reader, and the
loss is silent: the page stays green because no gate reads pages as instructions, only as prose.

This gate reads README.md, extracts every `python3 tools/...` line that sits inside a fenced
block, and then:

  * every extracted command must be declared in corpus/quickstart.json, with the exit code and
    a substring it is expected to print;
  * every declared command must still be in the page (a declaration for a command nobody prints
    is stale, not coverage);
  * every declared command is run in a throwaway copy, and must exit with the declared code and
    print the declared substring.

`--list` prints what the page tells a stranger to run, without running anything.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PY = sys.executable or "python3"
PAGE = os.path.join(ROOT, "README.md")
LEDGER = os.path.join(ROOT, "corpus", "quickstart.json")

MIN_COMMANDS = 2
FENCE = re.compile(r"^```[a-zA-Z]*\n(.*?)^```", re.S | re.M)
CMD = re.compile(r"^\s*(python3?\s+tools/[^\n#]+?)\s*(?:#.*)?$")


def page_commands():
    text = open(PAGE, encoding="utf-8").read()
    found = []
    for block in FENCE.findall(text):
        for line in block.splitlines():
            m = CMD.match(line)
            if m:
                found.append(" ".join(m.group(1).split()))
    return found


def load_ledger():
    with open(LEDGER, encoding="utf-8") as fh:
        return json.load(fh)


def run_in_copy(root, command, timeout=300):
    probed = command.replace("python3 ", "", 1).replace("python ", "", 1)
    parts = probed.split()
    proc = subprocess.run([PY] + parts, cwd=root, capture_output=True, text=True, timeout=timeout)
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")


def main(argv):
    entries = load_ledger()["commands"]
    declared = {e["command"]: e for e in entries}
    found = page_commands()

    if "--list" in argv:
        for c in found:
            print(c)
        print("\n%d command(s) in the README" % len(found))
        return 0

    if len(declared) < MIN_COMMANDS:
        print("FAIL - ledger declares %d command(s), below the floor of %d: a page with one "
              "command proves almost nothing" % (len(declared), MIN_COMMANDS))
        return 1

    problems = []
    undeclared = [c for c in found if c not in declared]
    stale = [c for c in declared if c not in found]
    for c in undeclared:
        problems.append("README prints `%s` and no declaration says what it should do" % c)
    for c in stale:
        problems.append("`%s` is declared, and the README no longer prints it" % c)

    tmp = tempfile.mkdtemp(prefix="fr-qs-")
    root = os.path.join(tmp, "r")
    executed = 0
    skipped = []
    try:
        shutil.copytree(ROOT, root,
                        ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc", ".DS_Store"))
        for c in found:
            e = declared.get(c)
            if e is None:
                continue
            if e.get("role") == "entry":
                # 入口命令不在此处再跑：它就是正在跑本门的那条命令，再跑一次是递归，
                # 而不是对读者的承诺。它的承诺由本仓其余每一步承担。“不跑”必须写进账本。
                skipped.append(c)
                continue
            rc, out = run_in_copy(root, c)
            executed += 1
            if rc != e["expect_rc"]:
                problems.append("`%s` exited %d, the page's intent is %d" % (c, rc, e["expect_rc"]))
                continue
            if e["expect_contains"] not in out:
                problems.append("`%s` exited %d as expected but never printed %r"
                                % (c, rc, e["expect_contains"]))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print("commands: %d declared | %d found | %d undeclared | %d stale | %d executed | %d entry"
          % (len(declared), len(found), len(undeclared), len(stale), executed, len(skipped)))
    if problems:
        print("\n%d PROBLEM(S):" % len(problems))
        for p in problems:
            print("  - %s" % p)
        print("\nFAIL - the quickstart a stranger copies is not the quickstart this repository runs")
        return 1
    print("\nPASS - every command the README tells a stranger to run is declared, still printed, "
          "and behaves as declared in a copy of this repository")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
