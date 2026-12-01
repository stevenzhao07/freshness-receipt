#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""run_traps_v6.py — 同一批十六件负控，在 v6 规则下再跑一遍。

v5 的照旧跑（tools/run_traps.py 不改），这一支只回答一个问题：
"把锚搬进被签的核心之后，这十六件还拒得对不对、拒得是不是原来那个理由？"

用法：
  python3 tools/run_traps_v6.py              参考实现跑一遍
  python3 tools/run_traps_v6.py --verdicts f  用你自己的判定 {file: verdict}
退出码 0 = 全部非 FRESH_VALID，且理由与 v5 期望一致。
"""
import argparse, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "reference"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--verdicts")
    args = ap.parse_args()

    traps = json.load(open(os.path.join(ROOT, "corpus", "traps_v6.json"), encoding="utf-8"))
    keys = json.load(open(os.path.join(ROOT, "corpus", "keys.json"), encoding="utf-8"))["keys"]
    cases = traps["cases"]

    verdicts = {}
    if args.verdicts:
        verdicts = json.load(open(args.verdicts, encoding="utf-8"))
    else:
        import revfresh_v6 as impl
        for c in cases:
            name = c.get("keyName") or ("base" if c["kind"] == "profile" else "hmacTest")
            k = dict(keys[name])
            if "secretHex" in k:
                k["secret"] = bytes.fromhex(k.pop("secretHex"))
            prev = keys.get(c.get("previousKeyName"))
            if prev is not None:
                prev = dict(prev)
                if "secretHex" in prev:
                    prev["secret"] = bytes.fromhex(prev.pop("secretHex"))
                r = impl.verify(c["receipt"], c["at"], k, c["evidence"], previous_key=prev)
            else:
                r = impl.verify(c["receipt"], c["at"], k, c["evidence"])
            verdicts[c["file"]] = r["verdict"]

    bad, delta = [], []
    for c in cases:
        v = verdicts.get(c["file"])
        if v is None or v == "FRESH_VALID":
            note = "FALSE-ACCEPT" if v else "MISSING"
            bad.append(c["file"])
        elif v != c["expected"]:
            note = "reason-delta (v5 expected %s)" % c["expected"]
            delta.append(c["file"])
        else:
            note = "OK"
        print("%-44s got %-44s %s" % (c["file"], v, note))
    print("\n%d/%d refused; %d false-accept(s); %d reason-delta(s)"
          % (len(cases) - len(bad), len(cases), len(bad), len(delta)))
    if delta:
        print("v6 must refuse the same cases for the same reasons as v5; run tools/fork_v6.py again")
        return 1
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
