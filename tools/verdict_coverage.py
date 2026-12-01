#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verdict_coverage.py - every word the machine can say has been said at least once.

The reference verifier can return twenty-one different verdicts. Until this file, the shipped
corpus exercised nine of them: the sixteen traps plus their v6 replay all refuse, so they speak
only the refusal half. FRESH_VALID, REVOKED, SUSPENDED, UNSUPPORTED_SCHEMA and the rest were
reachable in the code and never reached by any published case. A branch nobody exercises is a
branch nobody has checked, and "16 of 16 refused" says nothing about it.

corpus/profile/ now carries the forty-one profile cases that were built for the v5 package and
run on both machines then. Each one states its own expected verdict. This gate:

  1. replays all forty-one through reference/revfresh.py and requires every case to still
     produce the verdict it states - a corpus that has drifted from the code is not a corpus;
  2. takes the union of verdicts actually produced and compares it with the vocabulary the
     implementation declares (revfresh.VERDICTS), in both implementations, which must agree;
  3. fails if a single word is missing or if a word is produced that the vocabulary does not
     contain.

Usage: python3 tools/verdict_coverage.py
Exit 0 = forty-one of forty-one agree, twenty-one of twenty-one words spoken, nothing unknown.
"""
import glob, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PROFILE = os.path.join(ROOT, "corpus", "profile")
KEYS_PATH = os.path.join(ROOT, "corpus", "keys.json")
MIN_WORDS = 21

sys.path.insert(0, os.path.join(ROOT, "reference"))
import revfresh  # noqa: E402
import revfresh_v6  # noqa: E402


def key_of(keys, name):
    k = dict(keys[name])
    if "secretHex" in k:
        k["secret"] = bytes.fromhex(k.pop("secretHex"))
    return k


def main():
    v5 = set(revfresh.VERDICTS)
    v6 = set(revfresh_v6.VERDICTS)
    if v5 != v6:
        print("FAIL - the two implementations declare different vocabularies: %s"
              % sorted(v5 ^ v6))
        return 1
    if len(v5) < MIN_WORDS:
        print("FAIL - the vocabulary shrank to %d words; a gate that counts fewer words than"
              " the code can say is measuring a smaller thing than it claims" % len(v5))
        return 1

    files = sorted(glob.glob(os.path.join(PROFILE, "*.json")))
    if not files:
        print("FAIL - corpus/profile/ is empty: no case speaks for the words below")
        return 1
    with open(KEYS_PATH, encoding="utf-8") as fh:
        keys = json.load(fh)["keys"]

    spoken, agreed, problems = set(), 0, []
    for path in files:
        with open(path, encoding="utf-8") as fh:
            case = json.load(fh)
        name = os.path.basename(path)
        if "receipt" not in case or "at" not in case or "expected" not in case:
            problems.append("%s is not a case (no receipt/at/expected)" % name)
            continue
        r = revfresh.verify(case["receipt"], case["at"],
                            key_of(keys, case.get("keyName") or "hmacTest"),
                            case.get("evidence"), parent=case.get("parent"))
        spoken.add(r["verdict"])
        if r["verdict"] == case["expected"]:
            agreed += 1
        else:
            problems.append("%s states %s, the reference now says %s"
                            % (name, case["expected"], r["verdict"]))

    missing = sorted(v5 - spoken)
    unknown = sorted(spoken - v5)

    print("cases: %d profile case(s) agree %d/%d" % (len(files), agreed, len(files)))
    print("verdicts: %d declared | %d spoken | %d missing | %d unknown"
          % (len(v5), len(spoken), len(missing), len(unknown)))

    if missing:
        problems.append("%d word(s) can be returned and no published case ever returns them: %s"
                        % (len(missing), ", ".join(missing)))
    if unknown:
        problems.append("%d word(s) came out that the vocabulary does not declare: %s"
                        % (len(unknown), ", ".join(unknown)))

    if problems:
        print("\n%d PROBLEM(S):" % len(problems))
        for p in problems:
            print("  - " + p)
        return 1

    print("\nPASS - every verdict the reference can return is produced by a shipped case that"
          " states it, and no case has drifted from the code it describes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
