#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""number_audit.py - numbers in prose must be recomputed, not retyped.

Twice in this repository's history a count written in a page went stale while every gate stayed
green: the sabotage list grew from eleven to twelve to thirteen, and each time the sentence in
the page had to be found and edited by hand. A hand-edited number is a number nobody checks.

The rule here is narrow on purpose. Only numbers that sit next to a countable noun are audited -
"13 gates", "22 steps", "21 words", "41 profile cases", "16 traps", "172 files", "34 rows" -
because those are the ones that mean a fact about this repository rather than a duration, a date
or a protocol constant. Each is compared with the quantity recomputed from the files themselves.
A number that disagrees is a page asserting something the repository does not contain.

What it deliberately does not do: judge prose, style, or numbers with no countable noun
(3600 seconds of tolerance, a 2026 date, a sha256 prefix). Those are not facts about counts,
and a gate that pretends to check them would be noise dressed as rigour.

Usage: python3 tools/number_audit.py
Exit 0 = every audited number in every page equals the quantity it names.
"""
import glob, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

PAGES = ([os.path.join(ROOT, "README.md"), os.path.join(ROOT, "README.zh-CN.md"),
          os.path.join(ROOT, "CLAIMS.md")]
         + sorted(glob.glob(os.path.join(ROOT, "docs", "*.md")))
         + sorted(glob.glob(os.path.join(ROOT, "docs", "zh-CN", "*.md"))))
MIN_AUDITED = 5

EN = re.compile(r'(\d+)\s+(profile\s+cases?|gates?|steps?|words?|traps?|files?|rows?|terms?)\b',
                re.I)
ZH = re.compile(r'(\d+)\s*(个词表|台门|件负控|个页面)')


def count_verify_steps():
    with open(os.path.join(ROOT, "tools", "verify_all.py"), encoding="utf-8") as fh:
        return sum(1 for l in fh if l.strip().startswith("ok = ")
                   and ("run_script(" in l or "run(" in l))


def count_gates():
    with open(os.path.join(ROOT, "tools", "gate_mutations.py"), encoding="utf-8") as fh:
        block = fh.read().split("CASES = [", 1)[1].split("\n]", 1)[0]
    return len(re.findall(r'\(\s*"[A-Za-z0-9_.]+\.py"', block))


def quantities():
    q = {}
    q["gates"] = count_gates()
    q["steps"] = count_verify_steps()
    with open(os.path.join(ROOT, "reference", "revfresh.py"), encoding="utf-8") as fh:
        pass
    sys.path.insert(0, os.path.join(ROOT, "reference"))
    import revfresh
    q["words"] = len(revfresh.VERDICTS)
    with open(os.path.join(ROOT, "corpus", "traps.json"), encoding="utf-8") as fh:
        q["traps"] = len(json.load(fh)["cases"])
    q["profile cases"] = len(glob.glob(os.path.join(ROOT, "corpus", "profile", "*.json")))
    with open(os.path.join(ROOT, "SHA256SUMS"), "rb") as fh:
        q["files"] = len([l for l in fh.read().decode("utf-8").replace("\r\n", "\n").split("\n")
                          if l.strip()])
    with open(os.path.join(ROOT, "CLAIMS.md"), encoding="utf-8") as fh:
        q["rows"] = len(re.findall(r'^\| C\d+ \|', fh.read(), re.M))
    with open(os.path.join(ROOT, "corpus", "semantic_registry.json"), encoding="utf-8") as fh:
        q["terms"] = len(json.load(fh)["entries"])
    q["pages"] = len(glob.glob(os.path.join(ROOT, "docs", "*.md")))
    return q


def main():
    q = quantities()
    problems, checked = [], 0
    for path in PAGES:
        if not os.path.exists(path):
            problems.append("%s is listed but does not exist" % os.path.relpath(path, ROOT))
            continue
        rel = os.path.relpath(path, ROOT).replace("\\", "/")
        fenced = False
        with open(path, encoding="utf-8") as fh:
            for lineno, line in enumerate(fh, 1):
                if line.lstrip().startswith("```"):
                    fenced = not fenced
                    continue
                # 围栏里的东西是当时的终端记录，不是本仓现在的计数：一份留在纸上的
                # 旧回执本来就该写着当时的 24 行，改它等于篡改记录。所以不审它。
                if fenced:
                    continue
                for m in EN.finditer(line):
                    n, unit = int(m.group(1)), m.group(2).lower().replace(" ", " ")
                    if unit.startswith("profile"):
                        unit = "profile cases"
                    elif unit.endswith("s") and unit not in q:
                        unit = unit[:-1]
                    if unit not in q:
                        continue
                    # 0 不是"本仓有多少"的写法，是反例算术（"0/0 gates failed" 读起来像成功）。
                    if n == 0:
                        continue
                    checked += 1
                    if n != q[unit]:
                        problems.append("%s:%d says %d %s, the repository has %d"
                                        % (rel, lineno, n, unit, q[unit]))
                for m in ZH.finditer(line):
                    n, unit = int(m.group(1)), m.group(2)
                    key = {"台门": "gates", "件负控": "traps", "条主张": "rows",
                           "个页面": "pages", "个词表": "terms"}.get(unit)
                    if key is None or n == 0:
                        continue
                    checked += 1
                    if n != q[key]:
                        problems.append("%s:%d says %d %s, the repository has %d"
                                        % (rel, lineno, n, unit, q[key]))

    print("audited: %d number(s) next to a countable noun, across %d page(s)"
          % (checked, len(PAGES)))
    print("quantities: " + ", ".join("%s=%d" % (k, v) for k, v in sorted(q.items())))
    # 一个都没审到的"通过"和没写这一门是一样的。页子被重写成"二十一个词"这种
    # 中文数字，本门就会静悄悄地什么也不查了，所以设下限。
    if checked < MIN_AUDITED:
        print("\nFAIL - only %d audited number(s); fewer than %d means the pages no longer state"
              " counts in a form this gate can check, which is a pass by vacancy"
              % (checked, MIN_AUDITED))
        return 1
    if problems:
        print("\n%d PROBLEM(S):" % len(problems))
        for p in problems:
            print("  - " + p)
        return 1
    print("\nPASS - every audited number in every page equals the quantity it names;"
          " no count is retyped, all of them are recomputed from the repository")
    return 0


if __name__ == "__main__":
    sys.exit(main())
