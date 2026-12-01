# 133 — Evidence that outlives its subject

A receipt is a statement about the repository, made at a moment. Nothing in this repository
checked whether the moment was still now. So a file that recorded *version 13* sat in a tree at
*version 17*, next to 98 newer entries, saying `89 blobs` and `sha256sums_entries: 88`. It was
readable, plausible, and false — not as a forgery, but as an **outlived statement**. That is the
same disease as C21: a claim about ourselves, taken as self-evident because it is written down.

## The three failures this gate closes

1. **A receipt that describes a past version of the repository** (the one that happened).
2. **A receipt that writes counts at all.** `blobs: 99` is true until the next commit and then it
   is a lie that nobody recomputes. The gate therefore *forbids* count fields inside pinned
   receipts — the count lives in the gate, computed at run time, never in prose.
3. **A gate that is vacuous.** If no receipt is pinned, `check_evidence.py` fails rather than
   reporting a pleasant zero. A checker with nothing to check is not a checker.

## What "pinned" means here

`measured_against.pins` holds one digest per surface the measurement depended on:

| surface | why it is pinned |
| --- | --- |
| `tools/` | the scripts that produced the numbers |
| `reference/` | the verdict logic the numbers are about |
| `corpus/` | the traps and registry the verdicts are keyed to |
| `SPEC.md` | the specification the receipts speak in |

Each digest is `sha256` over the sorted list of `sha256  path` lines for that surface, so a
receipt is bound to *bytes*, not to a version label someone typed. The four surfaces deliberately
**exclude** `evidence/` and `docs/`: a receipt can be regenerated or a page rewritten without
invalidating itself, and anything that actually changes what was measured turns every pinned
receipt red at once.

## Three statuses, one green

```
PINNED-CURRENT   pins match, no count fields   -> counts toward PASS
PINNED-STALE     pins differ, or a count field -> fails, naming the drifted surface
UNPINNED         older receipts, no pins       -> reported and counted, never called current
DATA             raw arrays (verdict dumps)    -> not a claim, not a receipt
```

The eleven unpinned receipts are not retro-fitted with today's pins. Writing today's digest into a
file that was measured against an older tree would be exactly the falsification this gate exists to
prevent, so they stay as they are and are printed as a liability count every run.

## Negative controls

The gate carries its own: `--selftest` feeds four synthetic receipts to the same classifier and
requires four correct verdicts (valid, drifted pin, count field present, unpinned). Then a live
control, run in the working copy and recorded here: appending **one comment line** to
`tools/abstention_counts.py` turns the gate red —

```
FAIL - pinned_cross_os_20261202.json: pins differ on tools
FAIL - 1 receipt(s) no longer describe this repository
```

— and restoring the file turns it green again. Both directions observed, not asserted.

## The second machine caught the gate itself

The first anonymous Linux clone did not go green. It reported `pins differ on tools`, `17` files
against `20`. The cause was not content drift: running the tools had created `__pycache__`, and the
digest was walking the directory including bytecode caches, so the same bytes measured differently
depending on whether someone had executed something there. A consistency check that is sensitive to
who ran what, where, is not a consistency check — it is a machine fingerprint. The walker now skips
`__pycache__`, `*.pyc`, `.git` and `.DS_Store`, and the surfaces are hashed over *published* files
only. This is the gate's first real defect, found by the thing the gate exists to demand: a second
machine, no credentials, nothing pre-warmed.


## What this does not prove

The pinned receipt in `evidence/pinned_cross_os_20261202.json` records runs by the author on two
machines. It proves the published bytes reproduce, and that the measurement still belongs to the
code it names. It does not prove anyone independent ran anything: `third_party` is still zero and
C14 stays NOT CLAIMED. A pin is a consistency proof, not an independence proof — the two are
routinely confused, and this repository has confused them before.
