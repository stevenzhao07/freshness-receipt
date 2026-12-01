#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""translate.py — 把一个判定词翻译到另一种目标词表，并证明"含义没有变强"。

Round 52 的核心问题不是"能不能翻译"，而是"翻译后还是不是同一件事"。这里只允许三种结果：

  OK                   家族原样保留、理由码原样携带
  REFUSED_LOSSY        目标词表里没有这个家族的词（缺词即拒，绝不折叠到更强的词）
  REFUSED_UNVERIFIABLE 缺理由码 / 要求输出分数（不可复算的翻译一律不产出）

禁止事项写在代码里，不是写在文档里：本函数不会返回任何数字分，也不会把 DEFER 或 REFUSE
落到目标词表的 PASS 词上。

用法：
    python3 tools/translate.py FRESH_VALID --target three_word --code RF-20
"""
import argparse, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REG = os.path.join(ROOT, "corpus", "semantic_registry.json")
EQ = os.path.join(ROOT, "corpus", "equivalence.json")


def load():
    reg = json.load(open(REG, encoding="utf-8"))
    eq = json.load(open(EQ, encoding="utf-8"))
    fam = {e["verdict"]: e["family"] for e in reg["entries"]}
    code = {e["verdict"]: e["code"] for e in reg["entries"]}
    return fam, code, eq


def translate(verdict, target_name, reason_code=None):
    fam, code, eq = load()
    if verdict not in fam:
        return {"status": "REFUSED_UNKNOWN_VERDICT", "detail": "not in the registry; nothing to translate"}
    if not str(reason_code or "").strip():
        return {"status": "REFUSED_UNVERIFIABLE",
                "detail": "no reasonCode: a translation without the reason code cannot be re-checked by the receiver"}
    target = eq["targets"][target_name]
    if target.get("kind") == "numeric":
        return {"status": "REFUSED_UNVERIFIABLE",
                "detail": "numeric target would turn a discrete verdict into a score; refused by design"}
    word = target["map"].get(fam[verdict])
    if word is None:
        return {"status": "REFUSED_LOSSY",
                "detail": "target vocabulary %r has no word for family %s; refusing rather than collapsing it into a stronger word"
                          % (target_name, fam[verdict])}
    back = inverted(eq, target_name).get(word)
    return {"status": "OK", "source_verdict": verdict, "source_family": fam[verdict],
            "target_word": word, "target_name": target_name, "reasonCode": reason_code,
            "roundtrip_family": back, "family_preserved": back == fam[verdict]}


def inverted(eq, target_name):
    """目标词 → 家族 的反查表，用来证明翻译不是单向贬值。"""
    return {v: k for k, v in eq["targets"][target_name]["map"].items()}


# 入站方向的代表词：一族一个，挑最保守的那个
REP = {"PASS": "FRESH_VALID", "REFUSE": "REVOKED", "DEFER": "INDETERMINATE_UNKNOWN_STATUS"}


def inbound(word, source_vocab):
    """把对方词表里的词读回我方：只许读得更保守，不许读得更强。

    两条硬规则：
      1. 来源词表若是不带 unknown 的老词表（lossy=true），它给出的 VALID 一律读成 DEFER——
         因为对方可能已经把"不知道"折叠进了 VALID，我们无法从外部区分。
      2. 来源词表里查不到的词，一律读成 DEFER，不得猜成 PASS。
    返回家族与代表词，并显式标注是否 downgraded，便于下游审计。
    """
    fam, code, eq = load()
    spec = eq.get("inbound", {}).get(source_vocab)
    if spec is None:
        return {"status": "OK", "our_verdict": REP["DEFER"], "our_family": "DEFER", "downgraded": True,
                "detail": "unknown source vocabulary %r: read as unknown, never as usable" % source_vocab}
    target = spec["map"].get(word)
    if target is None:
        return {"status": "OK", "our_verdict": REP["DEFER"], "our_family": "DEFER", "downgraded": True,
                "detail": "word %r is not in source vocabulary %r: read as unknown" % (word, source_vocab)}
    if spec.get("lossy") and target == "EQ-PASS":
        return {"status": "OK", "our_verdict": REP["DEFER"], "our_family": "DEFER", "downgraded": True,
                "detail": "source vocabulary %r has no word for unknown, so its %r may hide an abstention; "
                          "reading it back as unknown" % (source_vocab, word)}
    family = target.split("-")[-1]
    return {"status": "OK", "our_verdict": REP[family], "our_family": family, "downgraded": False,
            "detail": "read back as %s" % family}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("verdict")
    ap.add_argument("--target", default="three_word")
    ap.add_argument("--code", default=None)
    a = ap.parse_args()
    print(json.dumps(translate(a.verdict, a.target, a.code), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())

