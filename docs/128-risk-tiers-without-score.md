# 128 — Decision under uncertainty: three tiers, no score

The only machine-decidable dimension here is **reversibility**: "how important" is an opinion,
"can it be undone" is a property. Three tiers, four actions.

| tier | reversibility | PASS | REFUSE | DEFER |
|---|---|---|---|---|
| `T1_observable` | read-only | proceed | halt | degrade |
| `T2_reversible` | can be undone | proceed | halt | escalate_human |
| `T3_irreversible` | cannot be undone | proceed | halt | halt |

Five rules, machine-checked: only PASS may `proceed`; a refusal is a decision, never a delay,
so it may never `proceed` or `degrade`; a higher tier is never more permissive than a lower one;
an irreversible tier may not `degrade`; the policy file may contain no score, weight, threshold
or confidence field.

Measured: 3 tiers x 21 verdicts, zero violations; five injected violations all caught
(`DEFER -> proceed`, `REFUSE -> proceed`, tier 3 loosened, irreversible `degrade`, numeric field).

Deliberately out of scope: ranking risk, pricing risk, and knowing whether a human is awake at
03:00. Those are organisational facts. The guarantee is narrower and stronger: **at any risk
level, an unknown cannot be turned into "proceed" by the policy layer.**
