# 116 — Two external models, both wrongly accepted the same cases

We asked two hosted models to judge the same 47 receipts against the same frozen rule set.

| model | correct | false accepts |
|---|---|---|
| DeepSeek-V3 | 26/47 | 13 |
| Qwen2.5-72B | 19/47 | 15 |
| combined | — | 28/94 = 29.8% |

They agreed on twelve of the 28 wrong answers. That overlap is what became the 16 published
negative controls: a case both models accepted is not an edge case, it is a hole a judge
naturally falls into.

Raw rows, prompts and token usage are in `evidence/*_aggregate.json`. This is a measurement
of two models on one day, not a ranking of vendors.
