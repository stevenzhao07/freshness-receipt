# RF-21 — `REJECTED_UNSUPPORTED_ALGORITHM`

**家族 / Family:** REFUSE（拒绝）
**Term URL:** https://github.com/stevenzhao07/freshness-receipt/blob/main/docs/terms/RF-21-rejected-unsupported-algorithm.md

## 定义 / Definition

The named algorithm is not in the allowed set.

## 触发条件 / Trigger

alg not in {HMAC-SHA256, ED25519}

## 反例 / Counterexample

an allowed alg with a malformed key is RF-16

## 它不表示什么 / What it does not mean

- 它不是一个分数，也不是一个等级；同一个输入在同一规则集下永远得到同一个词。
- 它不因接收方的策略放宽而变强：任何把 `REJECTED_UNSUPPORTED_ALGORITHM` 译成"可用/有效"的做法都违反
  `corpus/semantic_registry.json` 的 `translation_rules`，`tools/check_registry.py` 会判失败。
- 目标词表里若没有同义词，正确做法是保留本词并注明，不是向上取整。

## 机器可读

见 `corpus/semantic_registry.json` 中 `code = "RF-21"` 的条目（判定词、家族、reasonCode、反例）。
