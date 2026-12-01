# RF-01 — `FRESH_VALID`

**家族 / Family:** PASS（放行）
**Term URL:** https://github.com/stevenzhao07/freshness-receipt/blob/main/docs/terms/RF-01-fresh-valid.md

## 定义 / Definition

Signature verified, key status is live at the stated check time, and the whole evidence chain is anchored before the decision.

## 触发条件 / Trigger

all checks pass

## 反例 / Counterexample

the same receipt with a check time one second before the evidence anchor is RF-08, not RF-01

## 它不表示什么 / What it does not mean

- 它不是一个分数，也不是一个等级；同一个输入在同一规则集下永远得到同一个词。
- 它不因接收方的策略放宽而变强：任何把 `FRESH_VALID` 译成"可用/有效"的做法都违反
  `corpus/semantic_registry.json` 的 `translation_rules`，`tools/check_registry.py` 会判失败。
- 目标词表里若没有同义词，正确做法是保留本词并注明，不是向上取整。

## 机器可读

见 `corpus/semantic_registry.json` 中 `code = "RF-01"` 的条目（判定词、家族、reasonCode、反例）。
