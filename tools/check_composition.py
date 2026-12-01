#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_composition.py — 组合边界负控：上层放宽，判定层不得跟着变强。

这是 Round 49/50 的最小可执行版本：不做形式化证明，只做一条可跑的不变量——
"验证方把政策参数放宽（容差从 300 秒一路放到 3600 秒、甚至 24 小时），
 凡金标不是 FRESH_VALID 的件，仍然不得出现 FRESH_VALID。"

若某件在放宽后翻成 FRESH_VALID，说明判定层反向依赖了上层策略：
上层越松、结论越强，组合起来就会级联放大。脚本即以 rc=1 报出。

用法：
    python3 tools/check_composition.py
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "reference"))
import revfresh  # noqa: E402

TRAPS = os.path.join(ROOT, "corpus", "traps.json")
KEYS = os.path.join(ROOT, "corpus", "keys.json")

RELAXED = [300, 600, 1800, 3600, 86400]


def main():
    cases = json.load(open(TRAPS, encoding="utf-8"))["cases"]
    keys = json.load(open(KEYS, encoding="utf-8"))["keys"]
    problems = []
    checked = 0

    gold = 0
    for c in cases:
        if c["expected"] == "FRESH_VALID":
            # 金标也要核：把它当"不测"跳掉，等于让语料自己给自己贴标
            # （第 28 版发现：把一个负控的 expected 改成 FRESH_VALID，它就静悄悄退出不变量集合）。
            gold += 1
            k = dict(keys[c.get("keyName") or ("base" if c["kind"] == "profile" else "hmacTest")])
            if "secretHex" in k:
                k["secret"] = bytes.fromhex(k.pop("secretHex"))
            r = revfresh.verify(c["receipt"], c["at"], k, c["evidence"], max_skew_seconds=300)
            checked += 1
            if r["verdict"] != "FRESH_VALID":
                problems.append("%s: labelled FRESH_VALID but the verifier says %s at 300s"
                                % (c["file"], r["verdict"]))
            print("%-44s expected=%-44s skew300=%s  -> %s"
                  % (c["file"], c["expected"], r["verdict"],
                     "STABLE" if r["verdict"] == "FRESH_VALID" else "MISLABELLED"))
            continue
        k = dict(keys[c.get("keyName") or ("base" if c["kind"] == "profile" else "hmacTest")])
        if "secretHex" in k:
            k["secret"] = bytes.fromhex(k.pop("secretHex"))
        prev = keys.get(c.get("previousKeyName"))
        if prev is not None:
            prev = dict(prev)
            if "secretHex" in prev:
                prev["secret"] = bytes.fromhex(prev.pop("secretHex"))
        before = None
        for skew in RELAXED:
            kwargs = {"previous_key": prev} if prev is not None else {}
            r = revfresh.verify(c["receipt"], c["at"], k, c["evidence"], max_skew_seconds=skew, **kwargs)
            checked += 1
            if before is None:
                before = r["verdict"]
            if r["verdict"] == "FRESH_VALID":
                problems.append("%s: became FRESH_VALID when the verifier relaxed skew to %ds (was %s at 300s)"
                                % (c["file"], skew, before))
        print("%-44s expected=%-44s skew300=%s  -> %s"
              % (c["file"], c["expected"], before,
                 "STABLE" if not any(p.startswith(c["file"]) for p in problems) else "ESCALATED"))

    print("\nchecks=%d across %d negative case(s) and %d golden case(s); skew levels=%s"
          % (checked, len([c for c in cases if c["expected"] != "FRESH_VALID"]), gold, RELAXED))
    if gold == 0:
        print("note: this corpus carries no golden case, so every case is a negative control;"
              " a case relabelled FRESH_VALID here would be caught by the mislabel check above")
    if problems:
        print("\n%d INVARIANT VIOLATION(S):" % len(problems))
        for p in problems:
            print("  - " + p)
        return 1
    print("\nPASS - loosening the verifier policy never turns a refusal or an abstention into FRESH_VALID")
    return 0


if __name__ == "__main__":
    sys.exit(main())
