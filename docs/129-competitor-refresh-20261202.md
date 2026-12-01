# 129 — Competitor refresh, 2026-12-02: eleven new sources, and the one gap we actually fill

All eleven were fetched today and marker-checked (`evidence/linkcheck_20261202.json`, 11/11).
Three of them matter more than anything in the earlier snapshot, because they either beat us
outright or name a gap that nothing implements.

## Behind us on statistics, and further behind than before

- **CORA** (arXiv 2604.09155) calibrates an execute/abstain boundary with **conformal risk control**
  against a user-specified harm budget, on a purpose-built 400-step mobile harm benchmark.
- **Role-stratified CRC** (arXiv 2607.24343) argues that action-level certification dilutes rare
  high-risk fields and certifies each semantic argument role separately — a formal per-role
  guarantee under exchangeability.
- **CAP** (PMLR v304) learns an instance-conditional abstention policy with a coverage guarantee.

We have 47 empirical cases and no guarantee. Saying anything else would be false. The one thing
these three share with us is the *direction*: refusal is a first-class outcome, not an error.

## They are also ahead on measured abstention quality

- **SABER** (arXiv 2605.18792) reports a 4-cell decision including "abstain", with a risk-coverage
  curve that Pareto-dominates every prompt-based abstainer it tested.
- **RiskEval** (arXiv 2601.07767) shows frontier models are *neither cost-aware nor strategically
  responsive* under high error penalties — "calibrated verbal confidence scores may not be
  sufficient to create trustworthy systems". That is an argument against confidence scores that we
  did not have to make, now made with data by someone else.
- **ECE** (arXiv 2607.18240) reaches 91.6% accuracy at 93.7% coverage, deferring 6/95 cases, and
  shows deferrals concentrate in low-reliability evidence (5/6 at source level L4).
- **EARS** (arXiv 2606.18668) publishes an abstention taxonomy (ambiguous query, insufficient input,
  missing capability, misrouting) and judge-calibration numbers per category.

## The gap we fill, and it is named in an IETF draft

`draft-prakash-aip-02`, step V7 "Revocation with Bounded Staleness":

> *A verifier MUST be configurable with a maximum acceptable staleness for cached revocation data,
> and MUST fail closed when its cached data is older than that bound … This revision does not
> specify … how freshness is represented, so V7 cannot yet be implemented interoperably. **No known
> implementation performs it.***

That is a standards-body statement of exactly what this repository does: a receipt that cannot be
made stale, an anchor that must precede the observation, and a verifier that refuses rather than
proceeds on stale or unanchored evidence. Six of the sixteen controls exist solely for those
cases (12, 16, 18, 23, 26, 29), and a seventh (24) refuses when the check is dated after the
observation it depends on.

`draft-hood-agtp-trust-00` goes further in one direction we do not: a trust score without
`trust_score_computed_at` MUST be rejected, and freshness thresholds are recommended **per
operation type**. That is our three reversibility tiers, expressed in scores instead of families.
They have the tiering rule in a draft; we have the deterministic verdict words and no score.
Neither of us has the other's half.

`draft-sharif-attp-01` and its PKI companion add kill switches, cascade revocation, and dormancy
decay with explicit penalty numbers — trust-score mechanics one level above the receipt layer,
where we deliberately do not go.

## What this changes in our claim sheet

Nothing we previously claimed, and one thing we can now say with a citation instead of a hope:
**the freshness representation AIP leaves unspecified is the one we publish, run, and refuse on.**

What we still cannot say: that we are ahead on guarantees, on abstention scoring, or on
enterprise adoption. On those three, today's search made the distance larger, not smaller.
