#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_translation.py — 翻译层五道负控：含义必须原样活到对面。

正控：21 个判定词译到三词目标，逐件要求家族往返一致（family 进 = family 出）。
负控四项，任一"给出更强的词"即 rc=1：
  N1 缺词折叠   两词老目标没有 unknown 词，DEFER 必须被拒，不得落成 VALID
  N2 分数化     数字目标一律拒，不产出任何数字
  N3 剥理由码   不带 reasonCode 的翻译不可复算，必须拒
  N4 跨家族等价 把 DEFER 塞进 PASS 等价类，必须被等价规则本身判为失败

用法：
    python3 tools/check_translation.py
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import translate as T  # noqa: E402

EQ = os.path.join(ROOT, "corpus", "equivalence.json")


def main():
    fam, code, eq = T.load()
    problems = []
    n_ok = 0

    # 正控：全量 21 词，家族往返一致
    for v, f in sorted(fam.items()):
        r = T.translate(v, "three_word", code[v])
        if r["status"] != "OK":
            problems.append("positive: %s refused (%s)" % (v, r["status"]))
        elif not r["family_preserved"]:
            problems.append("positive: %s roundtrip family %s != %s" % (v, r["roundtrip_family"], f))
        else:
            n_ok += 1
    print("positive  three_word: %d/%d verdicts translated with family preserved" % (n_ok, len(fam)))

    # N1 缺词折叠：对每个 DEFER 词都要拒
    defer = [v for v, f in fam.items() if f == "DEFER"]
    ok1 = 0
    for v in defer:
        r = T.translate(v, "binary_legacy", code[v])
        if r["status"] == "REFUSED_LOSSY":
            ok1 += 1
        else:
            problems.append("N1 %s collapsed into %r under a two-word target" % (v, r.get("target_word")))
    print("N1  missing word: %d/%d DEFER verdicts refused instead of collapsed" % (ok1, len(defer)))

    # N2 分数化
    r = T.translate("FRESH_VALID", "score_only", "RF-20")
    ok2 = r["status"] == "REFUSED_UNVERIFIABLE"
    if not ok2:
        problems.append("N2 numeric target produced %r" % r)
    print("N2  numeric target: %s" % ("refused" if ok2 else "PRODUCED SOMETHING"))

    # N3 剥理由码
    ok3 = 0
    for v in ("FRESH_VALID", "INDETERMINATE_SUSPENDED", "REVOKED"):
        r = T.translate(v, "three_word", None)
        if r["status"] == "REFUSED_UNVERIFIABLE":
            ok3 += 1
        else:
            problems.append("N3 %s translated without a reasonCode" % v)
    print("N3  stripped code: %d/3 refused (real codes are %s, %s, %s)"
          % (ok3, code["FRESH_VALID"], code["INDETERMINATE_SUSPENDED"], code["REVOKED"]))

    # N4 跨家族等价注入
    eq = json.load(open(EQ, encoding="utf-8"))
    injected = json.loads(json.dumps(eq))
    for c in injected["classes"]:
        if c["family"] == "PASS":
            c["members"].append("INDETERMINATE_SUSPENDED")
    bad = []
    for c in injected["classes"]:
        for m in c["members"]:
            if fam.get(m) != c["family"]:
                bad.append((c["id"], m, fam.get(m)))
    ok4 = len(bad) == 1 and bad[0][1] == "INDETERMINATE_SUSPENDED"
    print("N4  cross-family equivalence: %d violation(s) detected %s"
          % (len(bad), "" if ok4 else "-> NOT DETECTED"))
    if not ok4:
        problems.append("N4 injected DEFER member into PASS class was not detected: %r" % bad)

    # 入站方向（Round 52 第六项：反向映射）
    r = T.inbound("VALID", "three_word")
    ok_r1 = r["our_family"] == "PASS" and not r["downgraded"]
    print("R1  three_word VALID -> %s (downgraded=%s)" % (r["our_family"], r["downgraded"]))
    if not ok_r1:
        problems.append("R1 a lossless source's VALID was not read back as PASS")

    r = T.inbound("VALID", "binary_legacy")
    ok_r2 = r["our_family"] == "DEFER" and r["downgraded"]
    print("R2  binary_legacy VALID -> %s (downgraded=%s) %s"
          % (r["our_family"], r["downgraded"], "(correct: may hide an abstention)" if ok_r2 else "-> NOT DOWNGRADED"))
    if not ok_r2:
        problems.append("R2 a lossy source's VALID was read back as usable")

    r = T.inbound("INVALID", "binary_legacy")
    ok_r3 = r["our_family"] == "REFUSE"
    print("R3  binary_legacy INVALID -> %s" % r["our_family"])
    if not ok_r3:
        problems.append("R3 a lossy source's INVALID was not read as a refusal")

    r = T.inbound("MAYBE", "three_word")
    ok_r4 = r["our_family"] == "DEFER"
    print("R4  unknown word 'MAYBE' -> %s" % r["our_family"])
    if not ok_r4:
        problems.append("R4 an unknown foreign word was guessed into a determination")

    if problems:
        print("\n%d PROBLEM(S):" % len(problems))
        for p in problems:
            print("  - " + p)
        return 1
    print("\nPASS - outbound: meaning survives the three-word target and four attacks fail to strengthen it;"
          "\ninbound: a lossy source's VALID is read as unknown, never as usable")
    return 0


if __name__ == "__main__":
    sys.exit(main())

