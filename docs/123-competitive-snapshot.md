# 123 — Competitive snapshot: composition, minimalism, abstention, semantics

Twelve sources, each fetched and marker-checked (`117`). Grouped by the four things agent-trust
infrastructure is actually being judged on:

- **Composition.** InterSAGE (arXiv 2608.13030) has a dedicated section on composition failure
  and isolates it structurally (depend downward only, separate failure domains). TAN
  (arXiv 2605.19035) treats trust as a transition-function invariant.
- **Protocol minimalism.** TSP 1.0 was formally approved by Trust Over IP in 2026-11: post-quantum
  built in, CESR encoding, transport-agnostic.
- **Semantic equivalence.** IETF `draft-durga-mcp-a2a-semantic-metering` is writing CPSEP proofs
  of cross-protocol equivalence and names translation downgrade as an attack surface.
- **Measured abstention.** TRAPSBench/PECS (arXiv 2608.13167) runs 1,404 paired cases and
  scores "should have abstained but did not" versus "could have decided but abstained"; best
  result 0.292.
- **Deployment evidence.** MolTrust (arXiv 2605.06738) runs on VC 2.0 + DID + Base L2, and its
  `Trust Score(0-100) -> APS Grade(0-3)` conversion is a live example of lossy translation.
- **Composition metrics.** Gaia-X's four Trust Indexes include `composability` and
  `semantic match` as first-class index entries.

What we can say honestly: **on all four broad roads we are behind.** What we have that is
narrow and checkable: deterministic verdict words, 21 unique reason codes, zero-dependency
offline recomputation, publicly runnable negative controls, negative controls on our own
harness, and identical hashes and verdicts on two operating systems.

What we must not say: that we are ahead overall, or that anyone outside has passed this.
