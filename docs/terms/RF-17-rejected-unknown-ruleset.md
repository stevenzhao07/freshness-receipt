# RF-17 — `REJECTED_UNKNOWN_RULESET`

**家族 / Family:** REFUSE（拒绝）
**Term URL:** https://github.com/stevenzhao07/freshness-receipt/blob/main/docs/terms/RF-17-rejected-unknown-ruleset.md

## 定义 / Definition

The receipt names a rule version or rule digest we do not hold; we cannot judge rules we cannot see.

## 触发条件 / Trigger

ruleVersion/ruleDigest not in registry

## 反例 / Counterexample

a missing rules object is RF-16

## 它不表示什么 / What it does not mean

- 它不是一个分数，也不是一个等级；同一个输入在同一规则集下永远得到同一个词。
- 它不因接收方的策略放宽而变强：任何把 `REJECTED_UNKNOWN_RULESET` 译成"可用/有效"的做法都违反
  `corpus/semantic_registry.json` 的 `translation_rules`，`tools/check_registry.py` 会判失败。
- 目标词表里若没有同义词，正确做法是保留本词并注明，不是向上取整。

## 机器可读

见 `corpus/semantic_registry.json` 中 `code = "RF-17"` 的条目（判定词、家族、reasonCode、反例）。
