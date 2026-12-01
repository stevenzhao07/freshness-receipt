#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""grade_controls.py — the grader a stranger is told to use must grade correctly.

README offers `run_traps.py --verdicts your_out.json` as the way a third party grades their own
implementation against this corpus. Until this version nothing had ever fed that path a file
that was *wrong*. A grader that says "0 false-accept(s)" to everything is indistinguishable from
a grader that works, and it is the one thing a third party would trust most.

This gate builds four verdict files - correct, three deliberate false accepts, four missing
entries, and malformed JSON - hands each to the same command the page offers, and requires the
numbers in the summary line to be the right numbers, plus no traceback in any of them.
"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PY = sys.executable or "python3"
TRAPS = os.path.join(ROOT, "corpus", "traps.json")

SUMMARY = "refused;"
MIN_CONTROLS = 3


def load_cases():
    with open(TRAPS, encoding="utf-8") as fh:
        return json.load(fh)["cases"]


def summarise(out):
    for line in out.splitlines():
        if SUMMARY in line:
            parts = line.split(";")
            refused = parts[0].strip().split("/")[0]
            false_accept = parts[1].strip().split()[0]
            delta = parts[2].strip().split()[0]
            return int(refused), int(false_accept), int(delta)
    return None


def main():
    cases = load_cases()
    total = len(cases)
    good = {c["file"]: c["expected"] for c in cases}

    flipped = dict(good)
    for c in cases[:3]:
        flipped[c["file"]] = "FRESH_VALID"

    partial = dict(good)
    for c in cases[:4]:
        partial.pop(c["file"], None)

    controls = [
        ("correct verdicts for every case", good, 0, total, 0, 0),
        ("three traps reported as FRESH_VALID", flipped, 1, total - 3, 3, 0),
        ("four cases left out entirely", partial, 1, total - 4, 4, 0),
        ("malformed JSON, the shape a stranger produces by accident", None, 2, None, None, None),
    ]

    if len(controls) < MIN_CONTROLS:
        print("FAIL - %d control(s), below the floor of %d: too few to tell a grader from a rubber stamp"
              % (len(controls), MIN_CONTROLS))
        return 1

    problems = []
    tmp = tempfile.mkdtemp(prefix="fr-grade-")
    try:
        path = os.path.join(tmp, "verdicts.json")
        for label, body, want_rc, want_refused, want_false, want_delta in controls:
            if body is None:
                with open(path, "w", encoding="utf-8") as fh:
                    fh.write('{"caseId": "01_ok.json", "verdict": ')
            else:
                with open(path, "w", encoding="utf-8") as fh:
                    json.dump([{"caseId": k, "verdict": v} for k, v in body.items()], fh)
            proc = subprocess.run(
                [PY, os.path.join("tools", "run_traps.py"), "--verdicts", path],
                cwd=ROOT, capture_output=True, text=True,
            )
            out = (proc.stdout or "") + (proc.stderr or "")
            if "Traceback" in out:
                problems.append("%s: answered with a traceback" % label)
                continue
            if proc.returncode != want_rc:
                problems.append("%s: exited %d, expected %d" % (label, proc.returncode, want_rc))
                continue
            if body is None:
                continue
            got = summarise(out)
            if got is None:
                problems.append("%s: no summary line" % label)
                continue
            if got != (want_refused, want_false, want_delta):
                problems.append("%s: reported %s, expected %s"
                                % (label, got, (want_refused, want_false, want_delta)))
    finally:
        for name in os.listdir(tmp):
            os.remove(os.path.join(tmp, name))
        os.rmdir(tmp)

    print("controls: %d | cases per file: %d | problems: %d" % (len(controls), total, len(problems)))
    if problems:
        print("\n%d PROBLEM(S):" % len(problems))
        for p in problems:
            print("  - %s" % p)
        print("\nFAIL - the grading path offered to strangers does not grade; it would certify anything")
        return 1
    print("\nPASS - correct verdicts pass, three false accepts and four omissions are counted, and "
          "malformed JSON answers with a usage error instead of a stack")
    return 0


if __name__ == "__main__":
    sys.exit(main())
