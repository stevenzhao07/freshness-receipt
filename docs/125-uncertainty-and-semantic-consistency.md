# 125 — Uncertainty and semantic consistency: what exists, what is absent, why

Twenty deliverables were requested across two rounds. This page states all twenty, without
rounding up.

**Machine-checked here:** evidence insufficiency (16 controls, exact reason words required);
unknown versus negative (10 DEFER words, 10 REFUSE words, not mergeable); uncertainty
propagation (one invariant: relax the verifier 300 s -> 24 h and nothing may escalate to
`FRESH_VALID`); false confidence detection (two external models: 7 and 9 cases decided when
the evidence was not there); semantic model and registry (21 words, each with definition,
trigger, counterexample, family, URL); anti-inflation rule (refusal-to-accept mapping fails);
competitive analysis (`123`).

**Partial:** conflict adjudication, semantic compatibility, cross-implementation tests,
version migration.

**Deliberately absent:** confidence calibration and risk-sensitive thresholds. A score can be
fabricated and interpolated; a threshold has to answer who set it and why, and it is more
dangerous than the receipt's own pinned skew because it does not travel with the evidence.

**Not attempted:** evidence-acquisition priority, misinterpretation threat model, enterprise
use cases. Stating this is cheaper than pretending they exist.

Numbers legend: `A` = decided when the evidence was insufficient (the cell that matters).
