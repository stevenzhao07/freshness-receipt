#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gen_terms.py — 把 21 个判定词生成"可寻址的术语页"，并回填 term_url。

为什么要有这一步：W3C VC Data Model 2.0 的语义互操作实践要求"每个新术语都必须有一个
URL，并配人类可读的定义文档"。我们的 21 个判定词此前只有代码里的一张映射表，没有可
寻址的术语。这个脚本把登记表变成 21 个页面，每个页面一个稳定 URL。

跑法（改登记表后重跑一次）：
    python3 tools/gen_terms.py
"""
import json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REG = os.path.join(ROOT, "corpus", "semantic_registry.json")
TERMS = os.path.join(ROOT, "docs", "terms")
BASE = "https://github.com/stevenzhao07/freshness-receipt/blob/main/docs/terms/"

FAMILY_ZH = {"PASS": "放行", "REFUSE": "拒绝", "DEFER": "暂不判定（弃权）"}


def slug(verdict):
    return re.sub(r"[^a-z0-9-]+", "-", verdict.lower()).strip("-")


def main():
    reg = json.load(open(REG, encoding="utf-8"))
    os.makedirs(TERMS, exist_ok=True)
    for e in reg["entries"]:
        fn = "%s-%s.md" % (e["code"], slug(e["verdict"]))
        url = BASE + fn
        e["term_url"] = url
        body = """# {code} — `{verdict}`

**家族 / Family:** {fam}（{famzh}）
**Term URL:** {url}

## 定义 / Definition

{defi}

## 触发条件 / Trigger

{trig}

## 反例 / Counterexample

{cex}

## 它不表示什么 / What it does not mean

- 它不是一个分数，也不是一个等级；同一个输入在同一规则集下永远得到同一个词。
- 它不因接收方的策略放宽而变强：任何把 `{verdict}` 译成"可用/有效"的做法都违反
  `corpus/semantic_registry.json` 的 `translation_rules`，`tools/check_registry.py` 会判失败。
- 目标词表里若没有同义词，正确做法是保留本词并注明，不是向上取整。

## 机器可读

见 `corpus/semantic_registry.json` 中 `code = "{code}"` 的条目（判定词、家族、reasonCode、反例）。
""".format(code=e["code"], verdict=e["verdict"], fam=e["family"], famzh=FAMILY_ZH.get(e["family"], ""),
           url=url, defi=e["definition"], trig=e["trigger"], cex=e["counterexample"])
        open(os.path.join(TERMS, fn), "w", encoding="utf-8", newline="\n").write(body)
    json.dump(reg, open(REG, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=2)
    print("wrote %d term pages under docs/terms/, term_url filled in %s"
          % (len(reg["entries"]), os.path.relpath(REG, ROOT)))


if __name__ == "__main__":
    main()
