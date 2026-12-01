# 128 — Decision under uncertainty: three risk tiers, no score

## English

Round 51 asked for a risk-sensitive decision framework and an abstention policy.
We answer it without any number, because a number cannot be recomputed by the receiver.

**The only input dimension that is machine-decidable is reversibility.** "How important is this
action" is an opinion; "can this action be undone" is a property. So the policy has exactly three
tiers, ordered by reversibility, and four actions:

| tier | reversibility | PASS | REFUSE | DEFER |
|---|---|---|---|---|
| `T1_observable` | read-only | proceed | halt | **degrade** (continue without the credential) |
| `T2_reversible` | can be undone | proceed | halt | **escalate_human** |
| `T3_irreversible` | cannot be undone | proceed | halt | **halt** |

Five rules are machine-checked by `tools/check_policy.py`, and five injected violations are used
to prove the checker is not blind:

1. Only the PASS family may map to `proceed`.
2. A refusal is a decision, not a delay: it may never `proceed` or `degrade`.
3. A higher tier may never be more permissive than a lower tier for the same family.
4. An irreversible tier may not use `degrade` — there is nothing to fall back to.
5. The policy file may not contain a score, a weight, a threshold or a confidence field.

Measured: 3 tiers × 21 verdicts, zero violations; P1–P5 all detected (`DEFER→proceed`,
`REFUSE→proceed`, tier 3 loosened, irreversible `degrade`, numeric field).

What this deliberately does **not** do: it does not rank risk, does not price risk, and does not
decide whether a human is available at 03:00. Those are organisational facts, not facts about the
receipt. The framework only guarantees one thing — **an unknown can never be turned into a
"proceed" by the policy layer, at any risk level.**

## 中文

Round 51 要的"风险敏感决策框架"和"弃权政策"，我们不用任何数字来回答，因为数字无法被接收方复算。

**唯一能被机器判定的维度是"可逆性"**。"这件事有多重要"是看法，"这个动作能不能撤回"是属性。
所以策略只有三级、四个动作：只读观察（DEFER 可降级为"不用凭证继续"）、可撤销写入
（DEFER 必须交人工）、不可逆外部影响（DEFER 直接停）。

五条规则由 `tools/check_policy.py` 机器检查，并用五种注入证明检查器不是瞎的：只有 PASS 能
`proceed`；拒绝不是延迟，永远不许 `proceed` 或 `degrade`；高层级不得比低层级更松；不可逆层级
不得用 `degrade`；策略文件里不得出现分数、权重、阈值、置信字段。

这一层**故意不做**的事：不给风险排序、不给风险定价、不判断凌晨三点有没有人值班——那是组织
事实，不是回执事实。它只保证一件事：**任何风险等级下，未知都不可能被策略层变成"可继续"。**
