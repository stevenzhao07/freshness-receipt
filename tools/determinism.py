#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""determinism.py — two clean copies, the same code, the same commands; the record must be one record.

A verifier that prints a different number each time it runs is a rumour, not a record. Every
number in this repository is meant to be *recomputed*, which only means something if recomputing
it twice gives the same answer.

This gate copies the repository into two throwaway directories, runs the same command list in
each, strips only what is legitimately machine-specific (absolute paths, timings), and compares
the rest line by line. Order of dict keys, set iteration, locale-dependent formatting and
timestamps all show up here as differences, because in a receipt they are differences.

It refuses to pass on a short list: a command list that shrank to nothing cannot prove anything.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PY = sys.executable or "python3"

# Cheap, self-contained gates first; the presupposition-free re-reader and the two trap
# runners last, because those are the ones other gates lean on.
COMMANDS = [
    ("check_claim_numbers.py", []),
    ("number_audit.py", []),
    ("verdict_coverage.py", []),
    ("gate_coverage.py", []),
    ("check_registry.py", []),
    ("check_translation.py", []),
    ("check_policy.py", []),
    ("independent_pins.py", []),
    ("run_traps.py", ["--reference"]),
    ("run_traps_v6.py", []),
]
MIN_COMMANDS = 6

ENV = {k: v for k, v in os.environ.items() if not k.startswith("FR_")}
# 拷贝里只带这一门自己写下的两条开关。别的 FR_ 变量一概不带：最要命的是 FR_GM_RUN——
# 它是外层总验留给 check_claim_numbers 的"复用记录"，指向外层树的日志；带进拷贝里，
# 拷贝里的探针会拿外层的摘要去核自己，然后判红，这一门就把一次外部事故报成了不确定。
ENV["FR_NO_TOOL_PROBES"] = "1"
ENV["FR_NO_ESCAPE"] = "1"

TIME = re.compile(r"\b\d+(?:\.\d+)?\s*(?:ms|sec|seconds|s)\b")


def copy_once(dst):
    shutil.copytree(
        ROOT, dst,
        ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc", ".DS_Store"),
    )


def normalise(text, root):
    text = text.replace(root, "<ROOT>")
    text = text.replace(root.replace("\\", "/"), "<ROOT>")
    out = []
    for line in text.splitlines():
        line = TIME.sub("<T>", line.rstrip())
        out.append(line)
    return out


def run_one(root, tool, args):
    path = os.path.join("tools", tool)
    proc = subprocess.run(
        [PY, path] + args, cwd=root, capture_output=True, text=True, env=ENV
    )
    return proc.returncode, normalise(proc.stdout + proc.stderr, root)


def first_difference(a, b):
    for i in range(max(len(a), len(b))):
        la = a[i] if i < len(a) else "<no line>"
        lb = b[i] if i < len(b) else "<no line>"
        if la != lb:
            return i + 1, la, lb
    return None


def main():
    if len(COMMANDS) < MIN_COMMANDS:
        print("FAIL - command list shrank to %d, below the floor of %d: an empty comparison proves nothing"
              % (len(COMMANDS), MIN_COMMANDS))
        return 1

    tmp = tempfile.mkdtemp(prefix="fr-det-")
    a = os.path.join(tmp, "a")
    b = os.path.join(tmp, "b")
    problems = []
    compared = 0
    failing = 0
    try:
        copy_once(a)
        copy_once(b)
        for tool, args in COMMANDS:
            rca, outa = run_one(a, tool, args)
            rcb, outb = run_one(b, tool, args)
            compared += 1
            if rca != 0 or rcb != 0:
                failing += 1
                problems.append("%s exited %d/%d in the two copies (a failing command cannot testify to determinism)"
                                % (tool, rca, rcb))
                continue
            diff = first_difference(outa, outb)
            if diff:
                line_no, la, lb = diff
                problems.append("%s: first difference at output line %d\n      copy a: %s\n      copy b: %s"
                                % (tool, line_no, la, lb))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print("copies: 2 | commands: %d | failing: %d | differing: %d"
          % (compared, failing, len(problems)))
    if problems:
        print("\n%d PROBLEM(S):" % len(problems))
        for p in problems:
            print("  - %s" % p)
        print("\nFAIL - the same code printed two different records; every number here would be a rumour")
        return 1
    print("\nPASS - two clean copies of this repository, run side by side, printed the same record "
          "line for line; the numbers are recomputable, not merely reprinted")
    return 0


if __name__ == "__main__":
    sys.exit(main())
