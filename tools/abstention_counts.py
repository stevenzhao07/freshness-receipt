#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""abstention_counts.py — 把判定摊成"该弃未弃 / 不该弃而弃"两列，并对多份实现同表对比。

不引入评分、不引入阈值、不引入校准分：只用四格计数 + 逐件清单，让"弃权"成为可数的结果。
家族定义唯一来源是 corpus/semantic_registry.json（PASS / REFUSE / DEFER）。

四格（expected 为语料金标，observed 为某实现给出的判定）：
  A 该弃未弃     expected=DEFER，observed 给了 PASS 或 REFUSE
  B 不该弃而弃   expected=PASS/REFUSE，observed 给 DEFER
  C 方向对词不同 expected 与 observed 同在"给结论"一侧但词不同
  D 一致         expected 与 observed 同词

数据源（都在 evidence/ 下，均为原始回执）：
  * 两家外部模型 47 件的逐件结果：*_aggregate.json（rows[].file / verdict / expected）
  * 第二实现（Node）47 件判定：node_verdicts.json（只有 file→verdict，expected 由上面两张表补齐）
"""
import glob, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
EV = os.path.join(ROOT, "evidence")
REG = os.path.join(ROOT, "corpus", "semantic_registry.json")
OUT = os.path.join(EV, "abstention_counts_20261201.json")


def fam_map():
    reg = json.load(open(REG, encoding="utf-8"))
    return {e["verdict"]: e["family"] for e in reg["entries"]}, reg["families"]


def classify(fam, exp, obs):
    fe, fo = fam.get(exp), fam.get(obs)
    if exp == obs:
        return "D_agree"
    if fe == "DEFER" and fo in ("PASS", "REFUSE"):
        return "A_decided_when_should_defer"
    if fo == "DEFER" and fe in ("PASS", "REFUSE"):
        return "B_deferred_when_decision_possible"
    return "C_same_side_different_word"


def bucket(rows, fam):
    b = {}
    for r in rows:
        b.setdefault(classify(fam, r["expected"], r["observed"]), []).append(r["file"])
    return {k: {"n": len(v), "files": v} for k, v in sorted(b.items())}


def main():
    fam, families = fam_map()
    expected = {}
    impls = []

    for p in sorted(glob.glob(os.path.join(EV, "*_aggregate.json"))):
        d = json.load(open(p, encoding="utf-8"))
        rows = [{"file": r["file"], "expected": r["expected"], "observed": r["verdict"]} for r in d["rows"]]
        for r in rows:
            expected.setdefault(r["file"], r["expected"])
        impls.append({"implementation": "%s (%s)" % (d.get("provider", "?"), d.get("model", "?")),
                      "source": os.path.basename(p), "n": len(rows), "rows": rows})

    nv_path = os.path.join(EV, "node_verdicts.json")
    if os.path.exists(nv_path):
        nv = json.load(open(nv_path, encoding="utf-8"))
        rows = [{"file": f, "expected": expected.get(f), "observed": v} for f, v in nv.items()]
        rows = [r for r in rows if r["expected"]]
        impls.append({"implementation": "second implementation (Node)", "source": "node_verdicts.json",
                      "n": len(rows), "rows": rows})

    report = {"generated_by": "abstention_counts.py",
              "note": "Counts only. No score, no threshold, no calibration number. "
                      "Each cell is a case id, not a rate.",
              "families": families, "implementations": []}

    for impl in impls:
        bk = bucket(impl["rows"], fam)
        report["implementations"].append({"implementation": impl["implementation"], "source": impl["source"],
                                          "n": impl["n"], "buckets": bk})
        print("\n[%s] n=%d" % (impl["implementation"], impl["n"]))
        for k, v in bk.items():
            print("  %-34s %d  %s" % (k, v["n"], ", ".join(x.split("_")[0] for x in v["files"])))

    # 直接把"该弃未弃"作为可数的失败面：这是 Round 51 要的东西
    total_a = sum(i["buckets"].get("A_decided_when_should_defer", {}).get("n", 0) for i in report["implementations"])
    b_total = sum(i["buckets"].get("B_deferred_when_decision_possible", {}).get("n", 0)
                  for i in report["implementations"])
    print("\nsum over implementations: A(该弃未弃)=%d, B(不该弃而弃)=%d" % (total_a, b_total))
    report["summary"] = {"A_decided_when_should_defer_total": total_a,
                         "note": "A is the cell that matters: evidence was insufficient, yet a determination was returned."}

    json.dump(report, open(OUT, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=2)
    print("\n-> %s" % os.path.relpath(OUT, ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
