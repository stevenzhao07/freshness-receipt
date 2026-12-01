# 132 — The anchor becomes a proof: a closing path for the hole in 131

`docs/131` published a hole we found in ourselves: the evidence digest covers only `evidence.core`,
so the anchor — the only thing asserting "this evidence existed before the check" — was checked for
order and never for provenance. This note is the repair path, running, with its own controls.

## The construction

```
evidence.anchor = {"at": <iso>,
                   "proof": {"at", "coreDigest", "keyId", "sig"}}
```

- `coreDigest` = `sha256(canon(evidence.core))` — binds the anchor to *this* evidence, not to a
  description of it.
- `sig` = the **anchor issuer's** signature over `canon({at, coreDigest, keyId})`, where the anchor
  issuer is a party other than the subject key.
- Verification runs the v5 verdict first and only proceeds if it is `FRESH_VALID`; the anchor can
  only weaken a result, never strengthen one. Then four things are checked: the proof covers this
  core, the proof time equals the claimed anchor time, the anchor key is one we hold and is
  authorised for this subject, and the signature verifies.

A correct receipt returns `FRESH_VALID_ANCHORED` with `anchorProvenance: "third-party signature"`.

## Eleven controls, and what each one kills

| # | case | verdict |
|---|---|---|
| A1–A3 | anchor at 09:00:05Z, at 09:00:01Z, spelled `+08:00` | `FRESH_VALID_ANCHORED` |
| A4 | anchor between observation and check | `FRESH_VALID_ANCHORED` |
| A5 | anchor key without a subject restriction | `FRESH_VALID_ANCHORED` |
| R1 | no proof at all — the v5 behaviour | `REJECTED_ANCHOR_PROOF` |
| R2 | a valid proof about a *different* core | `REJECTED_ANCHOR_PROOF` |
| R3 | the claimed anchor time rewritten after signing | `REJECTED_ANCHOR_PROOF` |
| R4 | proof signed by an anchor key we do not hold | `REJECTED_ANCHOR_PROOF` |
| R5 | self-anchored with the subject key | `REJECTED_ANCHOR_PROOF` |
| R6 | signature zeroed | `REJECTED_ANCHOR_PROOF` |

Five accepted, six refused, and R3 is the one that used to pass: rewriting the anchor from
`09:00:05Z` to `09:00:04Z` used to verify, and now it does not.

## What this is, and what it is not

It is a **path**, not a default. `reference/anchorv6.py` is a wrapper; `revfresh.py`'s v5 payload is
untouched, the sixteen traps are untouched, `SPEC.md` still matches the v5 sealed copy, and a
verifier that does not call `verify_anchored` is exactly as exposed as it was yesterday.

Promoting it means changing the payload so the anchor lives inside the signed receipt rather than
inside the caller-supplied evidence — and that re-signs the whole corpus and bumps the spec. Until
that decision is taken, C21 keeps its NOT CLAIMED status, narrowed to "in default mode".
This is the smallest honest step toward closing it, and it is reproducible in one command.
