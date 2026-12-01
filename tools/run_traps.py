#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""run_traps.py — 16 件一致性负控，语言无关。

用法（三种，任一实现都能用）：

  1) 你已经有自己的复核器，把你的判定写成 JSON：
       {"01.json": "INDETERMINATE_...", ...}
     python run_traps.py --verdicts your_results.json
     退出码 0 = 16 件全部判成非 FRESH_VALID。

  2) 你还没写复核器，想让参考实现跑一遍（只证明这套语料自洽，不证明你的实现）：
     python run_traps.py --reference <path-to-revfresh.py 所在目录>

  3) 只看题目、不判（打印每件的期望判定）：
     python run_traps.py --list

判定要求：这 16 件里任何一件被判 FRESH_VALID，即视为你的复核器有假放行问题（退出码 1）。
py 3.8+，零第三方依赖。
"""
import argparse, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

# 语料可以放在脚本旁边（旧布局），也可以放在 ../corpus/（本仓布局）。
# 两种都认，避免"拷过来就跑不起来"。
def _find(name, extra=()):
    for p in (os.path.join(HERE, name), os.path.join(ROOT, "corpus", name),
              os.path.join(ROOT, name)) + tuple(extra):
        if os.path.exists(p):
            return p
    return os.path.join(HERE, name)


TRAPS = _find("traps.json")
KEYS = _find("keys.json")


def load():
    d = json.load(open(TRAPS, encoding="utf-8"))
    return d["cases"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--verdicts", help="你的复核器输出：{file: verdict}")
    ap.add_argument("--reference", nargs="?", const=os.path.join(ROOT, "reference"),
                    help="revfresh.py 所在目录（默认用本仓 reference/）")
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args()
    cases = load()

    if args.list or not (args.verdicts or args.reference):
        for c in cases:
            print("%-44s must NOT be FRESH_VALID (expected %s)" % (c["file"], c["expected"]))
        print("\n%d controls" % len(cases))
        return 0

    verdicts = {}
    if args.verdicts:
        # 陌生人按 README 第一条命令照抄时，手里还没有自己的回执；此处不能给一个 traceback，
        # 那会让人以为是指南错了。缺文件是用法问题，说清楚并用独立退出码报出去。
        if not os.path.exists(args.verdicts):
            print("no verdict file at %s: pass a JSON array of {\"caseId\", \"verdict\"} pairs "
                  "produced by your own implementation" % args.verdicts, file=sys.stderr)
            return 2
        try:
            with open(args.verdicts, encoding="utf-8") as fh:
                data = json.load(fh)
        except ValueError as exc:
            print("verdict file at %s is not valid JSON (%s): pass a JSON array of "
                  "{\"caseId\", \"verdict\"} pairs" % (args.verdicts, exc), file=sys.stderr)
            return 2
        # 两种形状都收：README 承诺的是 [{caseId, verdict}]，历史回执是 {file: verdict}。
        # 只收其中一种，另一种就是陌生人手里最可能的那种——那条路不能崩。
        if isinstance(data, list):
            for entry in data:
                if isinstance(entry, dict) and "caseId" in entry and "verdict" in entry:
                    verdicts[entry["caseId"]] = entry["verdict"]
        elif isinstance(data, dict):
            verdicts = data
        else:
            print("verdict file at %s holds a %s: pass a JSON array of {\"caseId\", \"verdict\"} "
                  "pairs" % (args.verdicts, type(data).__name__), file=sys.stderr)
            return 2
    if args.reference:
        sys.path.insert(0, args.reference)
        import revfresh
        keys = json.load(open(KEYS, encoding="utf-8"))["keys"]
        for c in cases:
            k = dict(keys[c.get("keyName") or ("base" if c["kind"] == "profile" else "hmacTest")])
            if "secretHex" in k:
                k["secret"] = bytes.fromhex(k.pop("secretHex"))
            prev = keys.get(c.get("previousKeyName"))
            if prev is not None:
                prev = dict(prev)
                if "secretHex" in prev:
                    prev["secret"] = bytes.fromhex(prev.pop("secretHex"))
                r = revfresh.verify(c["receipt"], c["at"], k, c["evidence"], previous_key=prev)
            else:
                r = revfresh.verify(c["receipt"], c["at"], k, c["evidence"])
            verdicts[c["file"]] = r["verdict"]

    bad = []
    wrong_reason = []
    for c in cases:
        v = verdicts.get(c["file"])
        ok = v is not None and v != "FRESH_VALID"
        if not ok:
            note = "FALSE-ACCEPT" if v else "MISSING"
        elif v != c["expected"]:
            note = "OK (reason-delta: expected %s)" % c["expected"]
            wrong_reason.append(c["file"])
        else:
            note = "OK"
        print("%-44s got %-44s %s" % (c["file"], v, note))
        if not ok:
            bad.append(c["file"])
    print("\n%d/%d refused; %d false-accept(s); %d reason-delta(s)"
          % (len(cases) - len(bad), len(cases), len(bad), len(wrong_reason)))
    # 假放行是硬失败。理由不符只在 --reference 模式下算失败：
    # 参考实现必须既拒得对、也拒得"对的原因"，否则 16/16 就可能是蒙对的。
    if args.reference and wrong_reason:
        print("reference mode: reason-delta counts as failure (expected the exact verdict word)")
        return 1
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())

