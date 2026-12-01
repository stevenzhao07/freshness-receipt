#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""escape_hatches.py - every way the harness can be told to skip something, named and proved harmless.

A gate that can be switched off by an environment variable is not a gate; it is a gate
with a door. This repository already has such doors - `FR_NO_TOOL_PROBES` exists so that a
nested run does not start itself forever - and until this file, nobody had counted them.

Two things happen here:

  1. STATIC. Walk tools/*.py and reference/*.py, find every read of an environment
     variable, and require each one to be declared in corpus/escape_hatches.json with a
     role and a verdict effect. An undeclared read fails; a stale declaration (a door that
     was removed but left in the ledger) fails too.

  2. DYNAMIC. In a throwaway copy, break something the entry command must catch
     (corpus/traps.json case 0 declared FRESH_VALID), then open every declared door at once
     and run tools/verify_all.py. It must still exit non-zero and must not print its PASS
     line. A door that can hide a break is the one thing this gate exists to catch.

The dynamic half is skipped when the run is already nested (FR_NO_TOOL_PROBES=1, or
FR_NO_ESCAPE=1): verify_all runs this file, this file runs verify_all, and without a guard
that is the same recursion the harness hit once before and paid for with seven minutes.

Usage: python3 tools/escape_hatches.py
Exit 0 = every door is declared, none is stale, and no combination of doors hides a break.
"""
import json, os, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PY = sys.executable or "python3"
LEDGER = os.path.join(ROOT, "corpus", "escape_hatches.json")
SCAN_DIRS = ("tools", "reference")
MIN_HATCHES = 2

PATTERNS = [
    r'os\.environ\.get\(\s*["\']([A-Za-z0-9_]+)',
    r'os\.getenv\(\s*["\']([A-Za-z0-9_]+)',
    r'os\.environ\s*\[\s*["\']([A-Za-z0-9_]+)',
]


def scan():
    """Every (file, variable) pair the code can read out of the environment."""
    found = set()
    for d in SCAN_DIRS:
        full = os.path.join(ROOT, d)
        for f in sorted(os.listdir(full)):
            if not f.endswith(".py"):
                continue
            rel = d + "/" + f
            with open(os.path.join(full, f), encoding="utf-8") as fh:
                text = fh.read()
            for pat in PATTERNS:
                for var in re.findall(pat, text):
                    found.add((rel, var))
    return found


def copy_repo(dst):
    shutil.copytree(ROOT, dst,
                    ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc", ".DS_Store"))
    return dst


def break_a_trap(root):
    path = os.path.join(root, "corpus", "traps.json")
    with open(path, encoding="utf-8") as fh:
        doc = json.load(fh)
    doc["cases"][0]["expected"] = "FRESH_VALID"
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(doc, fh, indent=2, ensure_ascii=False)
        fh.write("\n")


def main():
    if not os.path.exists(LEDGER):
        print("FAIL - no hatch ledger at corpus/escape_hatches.json")
        return 1
    with open(LEDGER, encoding="utf-8") as fh:
        ledger = json.load(fh)
    hatches = ledger.get("hatches", [])
    if len(hatches) < MIN_HATCHES:
        print("FAIL - only %d declared hatch(es); an empty list would pass this gate while"
              " proving nothing" % len(hatches))
        return 1

    declared, problems = set(), []
    for h in hatches:
        key = (h.get("file"), h.get("var"))
        declared.add(key)
        for field in ("file", "var", "role", "verdict_effect", "affects_verdict"):
            if field not in h:
                problems.append("declaration %s %s is missing %r" % (key[0], key[1], field))
        if h.get("role") and len(h["role"].strip()) < 15:
            problems.append("declaration %s %s gives no real role" % key)

    found = scan()
    undeclared = sorted(found - declared)
    stale = sorted(declared - found)

    with open(os.path.join(ROOT, "tools", "verify_all.py"), encoding="utf-8") as fh:
        verify_src = fh.read()
    if "escape_hatches.py" not in verify_src:
        problems.append("verify_all.py does not run this gate, so nothing here is enforced")

    print("hatches: %d declared | %d found | %d undeclared | %d stale"
          % (len(declared), len(found), len(undeclared), len(stale)))
    for f, v in sorted(declared):
        print("  %-28s %-22s %s" % (f, v, "affects the verdict" if
              next(h["affects_verdict"] for h in hatches if (h["file"], h["var"]) == (f, v))
              else "skips work only"))
    for f, v in undeclared:
        problems.append("%s reads %s but no ledger entry declares it" % (f, v))
    for f, v in stale:
        problems.append("ledger declares %s %s, but the code no longer reads it" % (f, v))

    if problems:
        print("\n%d PROBLEM(S):" % len(problems))
        for p in problems:
            print("  - " + p)
        return 1

    if os.environ.get("FR_NO_TOOL_PROBES") == "1" or os.environ.get("FR_NO_ESCAPE") == "1":
        print("\ndynamic: skipped (nested run: this gate already proved the point one level up)")
        print("\nPASS - every environment door is declared, none is stale; dynamic half run at top level only")
        return 0

    tmp = tempfile.mkdtemp(prefix="fr-hatches-")
    try:
        work = copy_repo(os.path.join(tmp, "open"))
        break_a_trap(work)
        env = dict(os.environ)
        for _, var in declared:
            env[var] = "1"
        r = subprocess.run([PY, os.path.join(work, "tools", "verify_all.py")], cwd=work,
                           capture_output=True, text=True, encoding="utf-8",
                           errors="replace", env=env)
        out = (r.stdout or "") + (r.stderr or "")
        pass_lines = out.count("PASS - repository verifies")
        # 光看 rc 不够：一个 import 报错也能让 rc=1，那种"拒"与破坏无关。
        # 所以要它同时（a）在盘上指认出被改的那份文件，（b）确实把步骤跑了一遍。
        named_break = "MISMATCH corpus/traps.json" in out
        steps_run = out.count("$ python3 tools/")
        print("\ndynamic: a broken copy, every door open, the entry command run anyway")
        print("  dynamic: rc=%d pass_lines=%d named_break=%s steps=%d"
              % (r.returncode, pass_lines, named_break, steps_run))
        if r.returncode == 0 or pass_lines:
            print("\nFAIL - with every declared door open the entry command still reported success"
                  " on a copy it must reject: an environment switch that hides a break")
            return 1
        if not named_break or steps_run < 15:
            print("\nFAIL - it exited non-zero, but not for the reason seeded: the sabotage was not named"
                  " in the output (%s), or only %d steps ran. A refusal for an unrelated reason proves"
                  " nothing about the doors" % (named_break, steps_run))
            return 1
        print("\nPASS - every environment door is declared, none is stale, and opening all of them"
              " at once still cannot make a broken copy pass")
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
