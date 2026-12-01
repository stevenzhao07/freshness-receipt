# 134 — Claims that are counted, not typed

`CLAIMS.md` is the file where this repository states what it is willing to be held to. It was
checked three ways: the cited file must exist, the named tool must actually run inside
`verify_all.py`, and no row may pretend to a third-party receipt. All three are about *plumbing*.
None of them checked the **numbers**.

So C3 sat in that table reading "89 blobs, 88 sums entries, identical eight steps" while the tree
held 102 entries and `verify_all.py` ran twelve steps. The number was not a lie anyone told; it
was a number nobody re-derived. Same failure as the stale cross-OS receipt, and worse for
sitting in the index of our honesty.

## The gate

`corpus/claim_numbers.json` declares, per claim, the tool that produces its number, a regex over
that tool's own stdout, and the numbers the claim states. `tools/check_claim_numbers.py` runs
each tool, pulls the numbers out of its output, and compares them position by position. A mismatch
is treated as **the claim being wrong, not the tool** — the fix is to correct the sentence.

Three properties make it more than a lint:

- **The denominator is inside the pattern.** C1's probe is `(\d+)/16 refused`, so quietly shrinking
  the corpus cannot make the claim pass by accident.
- **No probe, no credit.** Claims without a numeric probe are printed, by name, as `unmeasured`
  on every run. Today that is most of the table; saying so is the point.
- **The comparator is itself tested.** `--selftest` runs four synthetic cases (correct, wrong
  number, correct, wrong arity) and requires four agreements, because a comparison gate that has
  never been shown to reject is indistinguishable from one that always accepts.

## What it forced

Adding this gate immediately caught C3 and rewrote it: the claim now says "twelve steps on both,
and no file count is typed anywhere in the receipt" — pointing at the pinned receipt rather than
at a superseded summary file, and stating no count, since counts are now the gate's business.

It also caught a probe of my own: I first wrote C7's pattern from memory as `outbound round trips`,
which checked nothing because the tool prints `three_word: 21/21 verdicts translated`. A pattern
that never matches fails loudly here — that is the difference between this gate and the CLAIMS
table it replaces.

## What this does not prove

Most rows are still argument, not arithmetic — and "an unrelated third party has verified this
corpus" is not a number at all, so no probe can make it true. The gate raises the floor (nothing
typed gets through); it does not raise the ceiling. C14 still has no receipt.
