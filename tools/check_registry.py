#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_registry.py — 语义登记表的一致性检查（防"翻译即膨胀"）。

检查项：
  1. 登记表是否覆盖参考实现里的全部判定词（不多不少），且 reasonCode 一一对应；
  2. 每条是否都有 definition / trigger / counterexample / family；
  3. 语料里出现的 expected 判定词是否都在登记表里；
  4. 翻译规则是否可被机器检验：任何"允许映射"若指向 PASS 家族而源不是 PASS，即失败。

用法：
    python3 tools/check_registry.py
退出码 0 = 通过。
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REG = os.path.join(ROOT, "corpus", "semantic_registry.json")
TRAPS = os.path.join(ROOT, "corpus", "traps.json")
REF = os.path.join(ROOT, "reference", "revfresh.py")


def load_reference_table():
    """从参考实现里读出 VERDICTS 与 REASON_CODES，作为唯一真源。"""
    src = open(REF, encoding="utf-8").read()
    v = re.search(r"VERDICTS = \[(.*?)\]", src, re.S).group(1)
    verdicts = re.findall(r'"([A-Z_]+)"', v)
    rc = re.search(r"REASON_CODES = \{(.*?)\n\}", src, re.S).group(1)
    pairs = re.findall(r'"([A-Z_]+)":\s*"([A-Z]+-\d+)"', rc)
    return verdicts, dict(pairs)


def main():
    verdicts, codes = load_reference_table()
    reg = json.load(open(REG, encoding="utf-8"))
    entries = reg["entries"]
    by_verdict = {e["verdict"]: e for e in entries}
    problems = []

    # 1. 覆盖与一一对应
    missing = [v for v in verdicts if v not in by_verdict]
    extra = [v for v in by_verdict if v not in verdicts]
    if missing: problems.append("registry missing %d verdict(s): %s" % (len(missing), missing))
    if extra: problems.append("registry has %d verdict(s) not in reference: %s" % (len(extra), extra))
    for v, e in by_verdict.items():
        if v in codes and e.get("code") != codes[v]:
            problems.append("%s: registry says %s, reference says %s" % (v, e.get("code"), codes[v]))
    dup = len(entries) - len({e["code"] for e in entries})
    if dup: problems.append("%d duplicate reasonCode(s)" % dup)

    # 2. 必填字段
    for e in entries:
        for f in ("code", "verdict", "family", "definition", "trigger", "counterexample"):
            if not str(e.get(f, "")).strip():
                problems.append("%s: empty field %s" % (e.get("verdict"), f))
        if e.get("family") not in reg["families"]:
            problems.append("%s: family %r not in families" % (e.get("verdict"), e.get("family")))

    # 2b. 术语可寻址（W3C VC 2.0 语义互操作的实践要求）
    #     每个判定词必须有 term_url，且指向仓内真实存在的术语页；URL 形状必须可直达。
    TERMS = os.path.join(ROOT, "docs", "terms")
    tk = 0
    for e in entries:
        url = str(e.get("term_url", "")).strip()
        if not url:
            problems.append("%s: missing term_url (a new term needs a resolvable URL)" % e["verdict"])
            continue
        if "/docs/terms/" not in url or not url.startswith("https://"):
            problems.append("%s: term_url shape not resolvable: %s" % (e["verdict"], url))
            continue
        rel = url.split("/docs/terms/")[-1]
        f = os.path.join(TERMS, rel)
        if not os.path.exists(f):
            problems.append("%s: term_url points to a page that does not exist: docs/terms/%s"
                            % (e["verdict"], rel))
            continue
        if e["code"] not in rel or e["verdict"].lower().replace("_", "-") not in rel:
            problems.append("%s: term page name does not match code/verdict: %s" % (e["verdict"], rel))
            continue
        tk += 1

    # 3. 语料里出现的判定词必须在表内
    cases = json.load(open(TRAPS, encoding="utf-8"))["cases"]
    for c in cases:
        exp = c.get("expected")
        if exp and exp not in by_verdict:
            problems.append("case %s expects unregistered verdict %s" % (c.get("file"), exp))

    # 3b. 等价类：每个判定词恰好属于一个类，且类的 family 与登记表一致（跨家族等价永远非法）
    EQ = os.path.join(ROOT, "corpus", "equivalence.json")
    eq_ok = "absent"
    if os.path.exists(EQ):
        eq = json.load(open(EQ, encoding="utf-8"))
        seen = {}
        for c in eq.get("classes", []):
            for m in c.get("members", []):
                seen.setdefault(m, []).append(c.get("id"))
                if by_verdict.get(m, {}).get("family") != c.get("family"):
                    problems.append("equivalence: %s (%s) placed in class %s (family %s)"
                                    % (m, by_verdict.get(m, {}).get("family"), c.get("id"), c.get("family")))
        for v in by_verdict:
            if len(seen.get(v, [])) != 1:
                problems.append("equivalence: %s is in %d classes (must be exactly 1)"
                                % (v, len(seen.get(v, []))))
        eq_ok = "%d classes, 1 per verdict" % len(eq.get("classes", []))
    else:
        problems.append("equivalence.json missing: translation safety cannot be checked")

    # 4. 翻译方向：机器可验的反膨胀规则
    n_pass = sum(1 for e in entries if e["family"] == "PASS")
    allow = reg.get("allow_map", [])
    for m in allow:
        src_f = by_verdict.get(m.get("from"), {}).get("family")
        dst_f = by_verdict.get(m.get("to"), {}).get("family")
        if dst_f == "PASS" and src_f != "PASS":
            problems.append("inflation: %s (%s) -> %s (%s)" % (m.get("from"), src_f, m.get("to"), dst_f))

    print("reference verdicts: %d, reason codes: %d" % (len(verdicts), len(codes)))
    print("registry entries:   %d (PASS %d / REFUSE %d / DEFER %d)"
          % (len(entries), n_pass,
             sum(1 for e in entries if e["family"] == "REFUSE"),
             sum(1 for e in entries if e["family"] == "DEFER")))
    print("cases with expected verdict: %d" % len([c for c in cases if c.get("expected")]))
    print("term URLs resolvable:        %d" % tk)
    print("equivalence classes:         %s" % eq_ok)
    if problems:
        print("\n%d PROBLEM(S):" % len(problems))
        for p in problems: print("  - " + p)
        return 1
    print("\nPASS - every verdict has one meaning, and no mapping may turn a refusal into an accept")
    return 0


if __name__ == "__main__":
    sys.exit(main())
