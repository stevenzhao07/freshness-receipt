# 135 — A number that describes a receipt is still a number

The claim gate from the last version could only measure claims whose number comes out of a tool's
stdout. That left the interesting half untouched: "7 and 9 cases were decided when the evidence was
insufficient", "26/47 and 19/47", "12 citations fetched". Those numbers live *inside* evidence
receipts, where they had never been checked against the rows sitting next to them.

## What was added

`corpus/claim_numbers.json` now carries two probe kinds. `tool` reruns the program and reads its
output. `file` opens the receipt, walks a path, and applies one of two operations:

- `value` — the scalar at that path must equal the number the claim states;
- `len` — the container at that path must hold that many rows.

Every check is a plain `{at, op, expect}` triple; there is no expression language, so nothing in the
ledger can become a program. A claim may carry several probes (C11 has one per aggregate) and only
passes when all of them do.

The one that does real work is the pairing pattern in C10: the receipt states `n: 7` for the bucket
"decided when it should have deferred", and lists its case ids beside it. The probe pins **both** —
so a count can no longer outrun its own list, which is the exact shape of the defect this repository
has now hit three times: 89 blobs in a 102-entry tree, "twelve steps" when `verify_all.py` had
thirteen, and C3's stale sentence.

## Live control

Stated count changed by one, nothing else touched:

```
FAIL C10 evidence/abstention_counts_20261201.json value at ['implementations', 0, 'buckets',
        'A_decided_when_should_defer', 'n'] is 6, claim states 7
FAIL - 1 probe(s) disagree with the claim they measure
```

Restore the file and the gate is green again; `verify_all.py` confirms the restored bytes are the
published bytes. The gate's own comparator carries a self-test of eight synthetic cases — four on
stdout text, four on receipt paths — and requires all eight to agree.

## The split is the honest part

Printed at this version (the gate reprints it on every run, so trust the run, not this page):

```
claims: 24 rows | probed: 13 | measured: 13 (8 by tool, 5 by receipt arithmetic) | failed: 0
unmeasured: 11 (C3, C6, C8, C9, C13, C14, C15, C16, C19, C21, C24)
```

Those two totals are printed separately because they mean different things. A `tool` probe is
reproducible by anyone with the repository. A `file` probe proves only internal consistency: that the
receipt does not contradict itself. Calling both "verified" in one number would be the kind of
rounding this repository exists to avoid — so the gate refuses to round.

Eleven claims remain unmeasured on purpose: an argument ("no translation mapping may strengthen a
verdict") is not a count, and C14 — "an unrelated third party has verified this corpus" — cannot
become true by any probe at all.
