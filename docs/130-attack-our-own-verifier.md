# 130 — We attacked our own verifier, and it found a hole

Sixteen controls prove the refusals are right. They prove nothing else, and in particular they do
not prove that *anything is ever accepted*: a verifier that refuses everything also scores 16/16.
That is the same failure mode as a ruleset-less verifier rejecting for the wrong reason — it looks
green and tells you nothing.

So this round ran the other direction: `tools/forge.py` builds one compliant receipt, then attacks
it thirteen times.

## The positive control, published for the first time

A signed receipt with `status: valid`, a 300 s window, an observation at 09:00:00Z anchored at
09:00:05Z, checked at 09:00:10Z, decided at 09:00:20Z, verified at 09:02:00Z returns
**`FRESH_VALID`** with 190 s remaining. Until today that number had never been printed anywhere in
this repository.

## Thirteen forgeries, thirteen refusals

Four by someone without the key, nine by someone holding it — the second class is the realistic
threat, because they can sign anything they like:

| # | attempt | verdict |
|---|---|---|
| B1 | flip `status` to `revoked`, leave the signature | `REJECTED_BAD_SIGNATURE` |
| B2 | move `checkedAt` forward to widen the window | `REJECTED_BAD_SIGNATURE` |
| B3 | re-sign the whole payload with their own secret, keep our `keyId` | `REJECTED_BAD_SIGNATURE` |
| B4 | re-sign under a different `keyId` | `REJECTED_KEY_ID_MISMATCH` or `REJECTED_BAD_SIGNATURE` |
| B5 | sign `valid` but attach evidence that says `revoked` | `REJECTED_EVIDENCE_MISMATCH` |
| B6 | anchor the evidence after the check that relies on it | `INDETERMINATE_EVIDENCE_NOT_ANCHORED_BEFORE_CHECK` |
| B7 | reuse an observation older than the declared window | `INDETERMINATE_EVIDENCE_OBSERVED_TOO_EARLY` |
| B8 | date the check in the future | `INDETERMINATE_FUTURE_ANCHOR` |
| B9 | drop the `keyStatus` block | `INDETERMINATE_NO_KEY_STATUS` |
| B10 | claim `unknown` instead of `valid` while still saying `allow` | `REJECTED_MALFORMED` (E5 catches the contradiction first) |
| B11 | say `deny` while the status says `valid` | `REJECTED_MALFORMED` |
| B12 | move `keyStatus` outside the signed payload | `REJECTED_UNSIGNED_FIELD` |
| B13 | sign about a key other than the one being verified | `REJECTED_KEY_ID_MISMATCH` |

Zero were accepted. Two of them refuse for a *different* reason than we first guessed (B4 and B10),
and both are caught earlier than expected — the signature check runs before the key-identity check,
and the decision/status contradiction check runs before the status semantics. That is recorded
rather than tidied away: the script accepts either verdict word for those two, and says so.

## The hole: the issuer picks the window, and nothing caps it

C1 is not an attack that failed. It is an attack that **works**, and it was ours:

> A receipt that declares `maxStalenessSeconds: 315360000` — ten years — verifies as
> `FRESH_VALID` nine days later, under the default verifier.

Every rule we wrote about "the verifier may tighten but never loosen" applied to `skewSeconds` and
stopped there. The staleness window is signed by the issuer, so a careless or hostile issuer can
declare a window that outlives the key. The verifier was faithfully checking a number the attacker
chose.

Fixed the same day, additively: `verify(..., max_staleness_seconds=N)` takes the **minimum** of the
issuer's window and the verifier's own ceiling, mirroring the skew rule. C2 re-runs the ten-year
receipt with a one-hour ceiling and gets `STALE_KEY_STATUS` at the right moment. Default behaviour
is unchanged, so `SPEC.md` stays byte-identical to the v5 sealed copy and all 16 controls keep their
exact verdict words.

What the fix does not do: it is not in the v5 spec, it is off by default, and a verifier that does
not pass the argument is exactly as exposed as it was yesterday. That is why C19 exists as a row
saying we do not claim otherwise.

## What this changes

Two new claims and one new refusal to claim:

- **C18** — one compliant receipt is accepted, thirteen forgeries are refused by name, zero accepted.
- **C19** — we do **not** claim that the issuer's staleness window is bounded by default; only a
  verifier that passes the ceiling gets that.
