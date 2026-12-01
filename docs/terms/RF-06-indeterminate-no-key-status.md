# RF-06 — `INDETERMINATE_NO_KEY_STATUS`

**家族 / Family:** DEFER（暂不判定（弃权））
**Term URL:** https://github.com/stevenzhao07/freshness-receipt/blob/main/docs/terms/RF-06-indeterminate-no-key-status.md

## 定义 / Definition

No key status was supplied or resolvable.

## 触发条件 / Trigger

status missing

## 反例 / Counterexample

a supplied but unparseable status is RF-16

## 它不表示什么 / What it does not mean

- 它不是一个分数，也不是一个等级；同一个输入在同一规则集下永远得到同一个词。
- 它不因接收方的策略放宽而变强：任何把 `INDETERMINATE_NO_KEY_STATUS` 译成"可用/有效"的做法都违反
  `corpus/semantic_registry.json` 的 `translation_rules`，`tools/check_registry.py` 会判失败。
- 目标词表里若没有同义词，正确做法是保留本词并注明，不是向上取整。

## 机器可读

见 `corpus/semantic_registry.json` 中 `code = "RF-06"` 的条目（判定词、家族、reasonCode、反例）。
