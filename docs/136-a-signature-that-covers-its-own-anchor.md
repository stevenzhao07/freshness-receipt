# The anchor moves inside the signature

`136-a-signature-that-covers-its-own-anchor.md` · 2026-12-02 · part of the v6 delta

A receipt is supposed to answer one question: was the signing key still usable when the decision
was taken? A freshness answer needs a third time — when the evidence was observed, when the check
was made, and when the evidence is anchored to have existed. The first two are inside the signed
payload. The third, in v5, was not.

## What was verified, and what was merely present

v5 hashes `evidence.core` into `keyStatus.evidenceDigest`, and signs the payload that carries the
digest. So the digest is signed, the core is digested, and the chain is closed — over `core`. The
anchor sits in the sibling member:

```
evidence = { "core": {...}, "anchor": { "at": "09:00:05Z" } }
```

`anchor` is checked for *order* — not after the check, not after the signed decision, not before
the observation — and never for *provenance*. Nothing hashes it, so nothing signs it. Move it one
second and the verifier still says `FRESH_VALID`. That is printed, not asserted:
`tools/mutate_v6.py`, case T1, v5 column.

This is the same disease as a receipt that states a status its evidence contradicts — a field that
decides an answer while sitting outside anything that was authenticated. v5 caught forged evidence
and ignored evidence; it never caught an unsigned timestamp.

## The change is five lines, and the diff is the argument

`reference/revfresh_v6.py` is generated from the v5 file by `tools/fork_v6.py`, which asserts that
each replacement matches **exactly once**. Five edits: the schema string and its alias, the
evidence member set, the core member set, and where the anchor is read from. The digest rule is not
rewritten — v5 already hashes the whole `core`, so putting the anchor inside it is enough for the
signature to cover the anchor.

Because `core` changed, every `evidenceDigest` changed, so every vector had to be re-signed. The
migration (`tools/make_v6_corpus.py`) recomputes each v5 signature first, and stops if it cannot
reproduce it, so it never guesses which key signed what. Two things it deliberately did **not**
do: it did not repair case 38's version-less schema, and it did not add an anchor to case 12. A
migration that quietly fixes its own negative controls is a migration that has stopped measuring.

## Six ways to move an anchor, and the honest one

| case | what was done | v6 |
|---|---|---|
| T1 | rewrite `anchor.at` by −1 s, keep the signature | `REJECTED_EVIDENCE_MISMATCH` |
| T2 | same rewrite, digest recomputed, signed with a secret not in this repo | `REJECTED_BAD_SIGNATURE` |
| T3 | delete the anchor | `REJECTED_EVIDENCE_MISMATCH` |
| T4 | move the anchor back to the unsigned top level | `REJECTED_UNSIGNED_FIELD` |
| T5 | write the anchor as an integer, signed by the issuer | `REJECTED_MALFORMED` |
| T6 | anchor ten minutes after the check, signed by the issuer | `INDETERMINATE_EVIDENCE_NOT_ANCHORED_BEFORE_CHECK` |
| T7 | rewrite by −1 s and **honestly re-sign** | `FRESH_VALID` |

T7 is the row that keeps the other six honest. If a signed rewrite also failed, "refused" would
mean "the bytes are frozen", which proves nothing about keys. It passes, so what v6 protects is
the issuer's key: anyone who can sign can move the anchor and be believed, and anyone who cannot
sign cannot move it at all.

T6 is the second row worth reading. A genuine signature does not buy freshness: an anchor later
than the check is still indeterminate. The signature authenticates *who said when*, not *whether
when was true*.

## What this does not fix, said in the same breath

The anchor is still the issuer's claim about time, not a third party's observation of it. Signing
it does not make it independent. The independent construction — a second signature over
`{at, coreDigest, keyId}`, in `reference/anchorv6.py`, measured by `tools/check_anchor.py` — stays
what it was: a path, not a default. So `CLAIMS.md` keeps C21 (the default path authenticates the
anchor) at NOT CLAIMED, and states what v6 does in C25 and C26 instead of quietly upgrading C21.

Two smaller limits, both in `SPEC-v6.md`: only the HMAC vectors are migrated (the Ed25519 test
private keys are not in this repository, so those cannot be re-signed here), and all five fixture
keys share one test secret — in this repo "another key" means another `keyId`, not another secret,
which is why T2 brings its own.

## Where v6 stands

v6 is proposed, not released. `SPEC.md` is untouched and still byte-identical to the sealed v5
artifact; the delta lives in `SPEC-v6.md`; v5 remains the default ruleset; no row claims that
anyone else implements v6, and `evidence/third_party/` is still empty. What is new is that the
repository can now *show* the difference rather than describe it: one run prints `FRESH_VALID`
in the v5 column and a refusal in the v6 column for the same edit.

```
python3 tools/fork_v6.py        # five single hits, then regenerate the fork
python3 tools/run_traps_v6.py   # 16/16 refused, 0 reason deltas
python3 tools/mutate_v6.py      # 6/6 tamperings refused, 1 accepted by v5
```

All three are steps in `tools/verify_all.py`.
