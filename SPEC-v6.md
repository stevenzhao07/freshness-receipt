# freshness-receipt — v6 delta specification (2026-12-02)

> **Status: this is a delta, not a replacement.** `SPEC.md` is the normative v5 document and is
> unchanged, byte for byte, including when a v5 archive is unpacked next to it. v6 exists because
> v5 has a structural hole that no amount of extra checks on top of it could close, and closing it
> means moving one member — which re-signs every vector, so it cannot be absorbed silently into
> v5.

## 0. The hole, stated as the spec would need to state it

In v5:

```
evidence = { "core": { "subjectKeyId", "status", "observedAt" }, "anchor": { "at" } }
keyStatus.evidenceDigest = "sha256:" + SHA-256(JCS(core))
```

The digest covers `core`. The signature covers the payload, which carries the digest. Therefore
**`anchor` is covered by neither**: it sits beside the thing that is hashed, and nothing hashes it.
A verifier can move `anchor.at` from `09:00:05Z` to `09:00:04Z` and still return `FRESH_VALID`.
That is not a hypothetical: `tools/mutate_v6.py` prints it (case T1, v5 column).

This is the same defect class as "the receipt states a fact that nobody signed" — the format
caught forged evidence and ignored evidence, but an unsigned field could still carry the one value
that decides freshness.

## 1. The change

Exactly five edits to `reference/revfresh.py`, nothing else:

| # | v5 | v6 |
|---|---|---|
| 1 | `SCHEMA = "uibc.revocation_freshness/v5"` | `... /v6` |
| 2 | `SCHEMA_ALIASES` includes `freshness_receipt/v5` | includes `freshness_receipt/v6` |
| 3 | `evidence` members: `{"core", "anchor"}` | `{"core"}` only; a top-level `anchor` ⇒ `REJECTED_UNSIGNED_FIELD` |
| 4 | `core` members exactly `{subjectKeyId, status, observedAt}` | those three, with `anchor` permitted (its absence is *unanchored*, not *malformed*) |
| 5 | `anchor = evidence["anchor"]` | `anchor = core["anchor"]` |

Wire shape becomes:

```
evidence = { "core": { "subjectKeyId", "status", "observedAt", "anchor": { "at": <RFC3339 UTC> } } }
```

The digest rule is **not** restated with a special case: v5 already hashes the whole `core`
object, so putting the anchor inside it is enough. The ordering rules (anchor not after the check,
not after the signed decision, not before the observation; skew-tolerant) are unchanged in
substance and are applied to `core.anchor`.

`reference/revfresh_v6.py` is generated from the v5 file by `tools/fork_v6.py`, which asserts that
each of the five replacements matches **exactly once** and stops otherwise. A hand-edited fork
would drift; this one cannot drift silently.

## 2. What v6 buys, and what it does not

Buys:

- The anchor time is inside the issuer's signature. Changing it requires either breaking the
  digest (`REJECTED_EVIDENCE_MISMATCH`) or signing again with the issuer's key
  (`REJECTED_BAD_SIGNATURE` for anyone else). Measured: `tools/mutate_v6.py`, six tamperings
  refused, plus the honest re-sign accepted (T7) so the check is visibly about keys, not about
  refusing edits.

Does not buy:

- **Third-party observation of that time.** The signer is the issuer. v6 makes the anchor a
  *signed claim by the issuer*; it does not make it an *observation by someone else*. The
  independent-anchor construction stays where it was: `reference/anchorv6.py` +
  `tools/check_anchor.py`, still a path, still not a default, still `NOT CLAIMED`.
- **Anything about the truth of the timestamp's contents.** A signer may lie and sign the lie
  consistently.

## 3. Corpus

`corpus/traps_v6.json` holds the same sixteen negative controls, migrated: the anchor moves into
`core`, the digest is recomputed, and the payload is re-signed with the same key that signed the
v5 original (provenance step: `tools/make_v6_corpus.py` recomputes each v5 signature first and
refuses to guess). The migration deliberately does **not** repair anything: case 38 keeps its
version-less schema string, case 12 keeps its absent anchor. Measured result: 16/16 refused, 0
reason deltas versus v5 (`tools/run_traps_v6.py`).

Known limitation, stated rather than hidden: only HMAC-signed vectors are migrated. The Ed25519
test private keys are not in this repository (`corpus/keys.json` carries the public key only), so
those vectors cannot be re-signed here. A v6 vector set that includes Ed25519 needs the private
keys supplied by whoever holds them — which is the same thing that keeps `THIRD-PARTY` at zero.

Note on the fixtures: `hmacTest`, `hmacOther`, `base`, `noauth` and `prev` all use the **same**
test secret. In this repository, "another key" therefore means another `keyId`, not another
secret;
a test that wants a foreign signature must bring its own secret (T2 in `tools/mutate_v6.py`
does).

## 4. Status of v5

v5 remains the default and the only archived, timestamped artifact. Nothing in v6 changes the
meaning of a v5 receipt, and `SPEC.md` was not touched. v6 is a proposed successor supported by
two tools and one migrated corpus; it is not a released ruleset, and no claim in `CLAIMS.md`
asserts that anyone else has implemented it.

## 5. How to check this document

```
python3 tools/fork_v6.py          # regenerates the fork, asserts five single hits
python3 tools/run_traps_v6.py     # 16/16 refused, 0 reason deltas
python3 tools/mutate_v6.py        # v5 accepts the anchor rewrite; v6 refuses six ways
```

All three run in `tools/verify_all.py`. Zero third-party dependencies; Python 3.8+.
