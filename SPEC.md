# freshness-receipt — Implementer Specification (v5, 2026-12-01)

> v5 adds two optional payload members — `issuerKeyId` (which key the issuer says it signed
> with) and `previousKeyId` (one-hop rotation) — plus a per-verdict `reasonCode` annotation
> (§5e), and extends the closed member set accordingly. Both members are absent from the
> pre-v5 corpus lineage; the 41 cases were regenerated because they pin the schema string.
>
> v4 adds two things to v3: a clean result can no longer be reached without evidence (E7), and a
> receipt may name a predecessor it supersedes, with restoration from a denied state requiring a
> remediation record (E8). The schema string changed to `freshness_receipt/v4`; earlier versions:
> v3 closed the anchor/observation order (E6) and made the rule set content-addressable.
> rule set is pinned by content digest, not just by name (§5b). Everything else is unchanged.

This document is sufficient to write a conforming verifier **without reading any existing source code**. If something here is ambiguous, that is a defect in the spec: report it rather than guessing.

**Change from v0.** v0 verified that the evidence was *authentic* but never that it *agreed* with the receipt. A receipt could state `status: valid` while presenting genuine evidence of `status: revoked`, and be accepted: the format caught forgery but not ignoring. v1 adds five cross-checks (E1–E5, §5) and one verdict. Because the payload and verdict sets changed, the schema string changed too.

---

## 0. What you are verifying

A *receipt* answers exactly one question: **was the key that signed this decision still usable at the moment of checking?** It never answers "was the action authorised", "was the outcome good", or "who is accountable". Those are out of scope by design.

## 1. Wire format

```
envelope = { "at": <RFC3339 UTC>, "evidence": <object|null>, "keyName": <string>, "receipt": <receipt> }
```

Only `receipt` is verified. `at`, `evidence` and `keyName` belong to the harness that carries the receipt; they are **not** part of the signed artifact.

```
receipt = { "schema": "freshness_receipt/v5", "payload": <object>, "signature": <string> }
```

`receipt` is a **closed** object: members other than `schema`, `payload`, `signature` ⇒ `REJECTED_MALFORMED`.

## 2. Payload

Permitted members: `receiptId`, `issuer`, `decidedAt`, `subjectKeyId`, `alg`, `rules` (required) plus optional `decision`, `keyStatus`, `supersedes`, `remediation`. Anything else ⇒ `REJECTED_MALFORMED`.

Closed member set — exactly these keys may appear:

| member | required | notes |
|---|---|---|
| `receiptId` | yes | opaque string |
| `issuer` | yes | string |
| `decidedAt` | yes | RFC3339 UTC |
| `subjectKeyId` | yes | string, e.g. `sha256:…` |
| `alg` | yes | a string; the accepted set is read from `RULESET.json` `algorithms` (§4a), not hard-coded |
| `rules` | yes | object, exactly `ruleVersion` + `skewSeconds` (see §5b) |
| `decision` | no | `allow` or `deny`; must agree with `keyStatus.status` (see §5 E5) |
| `keyStatus` | no | object, see §4 |
| `issuerKeyId` | no | profile p1: string; must equal `subjectKeyId` and the verifying key's `keyId` |
| `previousKeyId` | no | profile p1: string; one-hop rotation predecessor, see §5e |

Any other member ⇒ `REJECTED_MALFORMED` — **including when the receipt is correctly signed.**

**v5 caveat.** The schema string changed from `v4` to `v5` when `issuerKeyId` and
`previousKeyId` joined the closed set, and the 41-case corpus was regenerated (every
receipt pins its schema string). A verifier implementing only v4 answers
`REJECTED_UNSUPPORTED_SCHEMA`, which is the intended "upgrade" signal, not a forgery
signal — but it cannot judge these receipts, and neither verdict is a substitute for
judging them.

## 3. Canonical form and signature

Canonicalisation (`canon`): JSON with keys sorted lexicographically at every level, separators `,` and `:` with no spaces, UTF-8 output, and **floating-point numbers rejected anywhere in the object** (integers only).

- `HMAC-SHA256`: `signature` = lowercase hex of `HMAC-SHA256(key = secret bytes, message = canon(payload))`.
- `ED25519`: `signature` = lowercase hex of the Ed25519 signature over `canon(payload)`, verified against a raw 32-byte public key.

Blank, non-hex or wrong-length `signature` ⇒ `REJECTED_BAD_SIGNATURE`.

## 4. `keyStatus`

Closed member set — exactly these keys:

| member | type | meaning |
|---|---|---|
| `resolver` | string | where the observation came from |
| `status` | string | closed vocabulary: `valid`, `revoked`, `compromised`, `expired`, `unknown`, `suspended` |
| `checkedAt` | RFC3339 UTC | when the status was observed |
| `maxStalenessSeconds` | integer ≥ 0 | how long that observation may be trusted |
| `evidenceDigest` | string | `"sha256:" + hex(sha256(canon(evidence.core)))` |

`status` outside the six values ⇒ `REJECTED_MALFORMED`.

## 5. Evidence object (optional input)

```
evidence = { "core": { "subjectKeyId", "status", "observedAt" }, "anchor": { "at", … } }
```

`core` must carry **exactly** those three members; `evidence` may carry only `core` and `anchor`.

Rules, applied only when evidence is supplied (otherwise the verdict carries `evidenceChecked=false`):

1. `evidenceDigest` must equal `sha256:` + hex(sha256(canon(core))) — else `REJECTED_EVIDENCE_MISMATCH`.
2. `anchor.at` must exist; missing ⇒ `INDETERMINATE_EVIDENCE_NOT_ANCHORED_BEFORE_CHECK`.
3. `anchor.at` must not be later than `checkedAt + 300 s`, and must not be later than `decidedAt + 300 s` — else `INDETERMINATE_EVIDENCE_NOT_ANCHORED_BEFORE_CHECK`. (Otherwise an issuer could mint "it was valid then" evidence after the fact.)
4. `core.observedAt` must not be earlier than `checkedAt − maxStalenessSeconds` — else `INDETERMINATE_EVIDENCE_OBSERVED_TOO_EARLY`.

**Cross-checks (E1–E4).** Authentic evidence is not enough: it must also agree with what the receipt says. All four failures are evaluated *after* rule 1 (digest) and before rule 4's time checks.

- **E1** `core.subjectKeyId ≠ payload.subjectKeyId` ⇒ `REJECTED_EVIDENCE_MISMATCH`. (Otherwise evidence about a different, healthy key can be attached to a compromised one.)
- **E2** `core.status ≠ keyStatus.status` ⇒ `REJECTED_EVIDENCE_MISMATCH`. (Otherwise an issuer whose key *is* revoked simply labels its own claim `valid` and attaches the genuine revoked evidence.)
- **E3** `core.observedAt > checkedAt + 300 s` ⇒ `INDETERMINATE_EVIDENCE_OBSERVED_AFTER_CHECK`. (A future observation has not happened yet.)
- **E4** `checkedAt > core.observedAt + 300 s` ⇒ `REJECTED_EVIDENCE_MISMATCH`. (Claiming to have checked much later than the observation shifts the staleness window forward.)

**E5 (payload self-consistency).** If `decision` is present it must be `allow` or `deny`, `allow` requires `status = valid`, and `deny` requires `status ≠ valid`; otherwise `REJECTED_MALFORMED`. This is a consistency rule, not a security rule: two contradictory statements in one signed payload will be read differently downstream.

## 5b. Pinned rules (why the payload carries its own allowance)

Every time comparison above needs a tolerance. If that tolerance lives in the verifier's environment, two verifiers holding the same bytes can reach different verdicts, and a later reader cannot reconstruct what tolerance was in force. So the tolerance travels **inside the signed payload**:

```
rules = { "ruleVersion": "rf-4", "skewSeconds": <integer 0..3600>, "ruleDigest": "sha256:<64 hex>" }
```

- The verifier computes `S = min(rules.skewSeconds, ceiling)` and must report the `S` it used.
- A verifier may only **tighten** (its ceiling may be lower), never widen: widening is a decision the signer must make inside the signature.
- `ruleVersion` identifies the rule set by name; `ruleDigest` identifies it by content: `sha256` over the canonical JSON of the rule-set document with its own `ruleDigest` member removed.
- Two receipts with different `ruleVersion` values are not comparable without an explicit mapping. Two rule-set documents with the same `ruleVersion` but different `ruleDigest` are **different rule sets** and must not be treated as interchangeable: same name, different rules, different answer.
- The verifier compares the pinned digest to the rule set it holds. Missing registry, unknown version, or digest mismatch ⇒ `REJECTED_UNKNOWN_RULESET`. Fail closed, never "assume the usual rules".
- A receipt without `rules` is `REJECTED_MALFORMED`: a verdict that cannot name its own tolerance cannot be rechecked.

Measured effect (see `README.md`): with the v1 design, a verifier-side ceiling of 3600 s turned 5 rejecting fixtures into valid ones. With `rules` pinned, ceilings of 600 / 3600 / 86400 s change **nothing**, and a ceiling of 0 only tightens (5 fixtures move from valid to indeterminate, none the other way).

## 5a. Evidence ordering (complete in v3)

Ordering constraints, all with tolerance `S`:

- anchor ≤ checkedAt, anchor ≤ decidedAt (E2)
- observedAt ≥ checkedAt − maxStalenessSeconds (E1), observedAt ≤ checkedAt + S (E3), checkedAt ≤ observedAt + S (E4)
- **anchor ≥ observedAt − S (E6, new in v3)**: an anchor that predates the observation anchors something other than this observation. Verdict `INDETERMINATE_EVIDENCE_ANCHOR_BEFORE_OBSERVATION`.

v2 left the last relation unchecked and a receipt could pass with an anchor from before the observation it claimed. That gap is closed here; the fixture `29_anchor_before_observed` holds the case.

## 5c. A clean result needs evidence (v4)

`FRESH_VALID` is the only verdict that asserts "nothing is wrong". It may not be reached without an evidence object:

- evidence absent and the receipt would otherwise be `FRESH_VALID` ⇒ `INDETERMINATE_EVIDENCE_NOT_SUPPLIED`.
- `REVOKED`, `STALE_KEY_STATUS`, `INDETERMINATE_UNKNOWN_STATUS`, `INDETERMINATE_SUSPENDED` and every rejection keep their verdict without evidence: a refusal never needed proof, and demanding it would make denying harder than allowing.

Up to v3 the absent-evidence path returned `FRESH_VALID` — the format failed open. A monitor that is down, or a caller that simply did not pass evidence through, produced the same verdict as a verified healthy key. Fixture `32_no_evidence_supplied` holds the case.

## 5d. Supersession and restoration (v4)

A receipt may carry a reference to the record it replaces:

- `supersedes`: string, a `receiptId`. Optional.
- `remediation`: `{"digest": "sha256:<64 hex>", "at": <RFC3339>}`. Optional; required only for restoration (below).

Rules (E8), checked after the evidence rules:

1. If `supersedes` is present, the named predecessor must be supplied to the verifier; if it is not ⇒ `INDETERMINATE_SUPERSESSION_UNVERIFIED`. A claim to replace a record that cannot be produced replaces nothing.
2. The supplied predecessor's `payload.receiptId` must equal `supersedes` ⇒ otherwise `INDETERMINATE_SUPERSESSION_UNVERIFIED`.
3. The predecessor's `decidedAt` must not be later than the successor's ⇒ otherwise `INDETERMINATE_SUPERSESSION_UNVERIFIED`.
4. If the predecessor's status is in `{revoked, compromised, expired}` and the successor claims `valid`, a `remediation` record is required, with `digest` a `sha256:` string and `at ≥` the predecessor's `checkedAt` ⇒ otherwise `INDETERMINATE_SUPERSESSION_UNVERIFIED`.

Shape errors in either field are `REJECTED_MALFORMED` (§6 step 11e). The verifier never walks the chain by itself: it checks the one link it was handed. Chain-wide history is out of scope here and is not claimed.

## 5e. Issuer binding and rotation (profile p1)

Two optional members, both checked **after** the signature and the `subjectKeyId` check, both absent from every case in the 41-case corpus.

**`issuerKeyId`** — the signing key the issuer says it used.

1. Must be a non-empty string ⇒ else `REJECTED_MALFORMED`.
2. Must equal `payload.subjectKeyId` ⇒ else `REJECTED_KEY_ID_MISMATCH` (one signature cannot vouch for two keys).
3. If the verifying key declares a `keyId`, must equal it ⇒ else `REJECTED_KEY_ID_MISMATCH`.

**Key-record `issuers`** — verifier-side, not part of the receipt. If the key record carries `issuers` as a list, `payload.issuer` must be one of them ⇒ else `REJECTED_KEY_ID_MISMATCH`. Without this, a stolen key signs a new receipt naming any issuer and verifies clean (round 37). The fix only holds when the deployment actually publishes an `issuers` list for each key; the format cannot invent one.

**`previousKeyId`** — the key this one replaced.

1. Non-empty string ⇒ else `REJECTED_MALFORMED`.
2. Must differ from `subjectKeyId` ⇒ else `REJECTED_MALFORMED` (an entry cannot be its own predecessor).
3. The predecessor must be supplied to the verifier and must declare the same `keyId` ⇒ else `INDETERMINATE_SUPERSESSION_UNVERIFIED`.

One hop only. The identifier is compared; the predecessor's key material is not proven to be the material that actually signed older receipts — that requires a key registry with historical material, which this project does not provide and does not claim.

**`reasonCode`** — returned with every verdict (RF-01…RF-21, one code per verdict word), for log and ticket reconciliation. It is an annotation on the result, not a member of the signed artifact, and it never changes a verdict.

## 4a. Algorithms are a registry, not a constant (new in rf-4)

Hard-coding "HMAC-SHA256 or ED25519" in a verifier makes the accepted set invisible to whoever reads a receipt later, and makes every future algorithm a code change rather than a registry change. `RULESET.json` carries:

```
"algorithms": { "HMAC-SHA256": "required", "ED25519": "recommended",
                "ES256": "unsupported", "EdDSA": "legacy-not-accepted" }
```

- status `required` or `recommended` ⇒ accepted;
- a name present with any other status ⇒ `REJECTED_UNSUPPORTED_ALGORITHM` (annotation `stated`, `accepts`, `registryStatus`): the verifier knows the name but will not honour it, which is a signal to upgrade, not a signal of forgery;
- a name absent from the registry ⇒ `REJECTED_MALFORMED`: nothing registered it, so nothing can be checked against it;
- registry absent or empty ⇒ `REJECTED_UNKNOWN_RULESET`.

The check runs **after** the rule set and its digest are validated, so a receipt cannot be held to a set of accepted algorithms that the verifier never agreed to. Fixtures 39 (ES256), 40 (EdDSA), 41 (RSA-PSS, unregistered).

## 6. Verdict procedure (order matters)

Evaluate at instant `at`. Time skew allowance: **`S = min(rules.skewSeconds, verifier ceiling)`**, where the verifier ceiling defaults to 300 s. The receipt pins its own allowance; a verifier may only tighten it.

1. `schema` not one of the accepted names of this version ⇒
    - if it has the shape `…/vN` (a version of this format) ⇒ `REJECTED_UNSUPPORTED_SCHEMA` (stated version returned; "you need to upgrade" is a different message from "this is broken")
    - otherwise ⇒ `REJECTED_MALFORMED`
2. `payload` missing/not object ⇒ `REJECTED_MALFORMED`
3. any required payload member missing ⇒ `REJECTED_MALFORMED`
4. payload has members outside §2 ⇒ `REJECTED_MALFORMED`
5. `alg` must be a string; the accepted set is decided at step 11d2
6. `keyStatus` present directly under `receipt` ⇒ `REJECTED_UNSIGNED_FIELD`
7. signature invalid ⇒ `REJECTED_BAD_SIGNATURE`
8. verifier key carries `keyId` and it differs from `payload.subjectKeyId` ⇒ `REJECTED_KEY_ID_MISMATCH`
9. `keyStatus` absent ⇒ `INDETERMINATE_NO_KEY_STATUS` (absence is never validity)
10. `keyStatus` not object / missing required member / undefined member ⇒ `REJECTED_MALFORMED`
11. `status` outside vocabulary ⇒ `REJECTED_MALFORMED`
11a. `decision` present and contradicting `status` (E5) ⇒ `REJECTED_MALFORMED`
11e. `supersedes`/`remediation` present with the wrong shape ⇒ `REJECTED_MALFORMED`
11b. `rules` missing / not exactly `ruleVersion`+`skewSeconds`+`ruleDigest` / `skewSeconds` not an integer in 0..3600 ⇒ `REJECTED_MALFORMED`
11c. `ruleVersion` unknown to the local registry, or `ruleDigest` ≠ digest of the held rule set ⇒ `REJECTED_UNKNOWN_RULESET`
11d. `ruleDigest` not a `sha256:` string ⇒ `REJECTED_MALFORMED`
11d2. `alg` decided against the registry (§4a): name registered but not accepted ⇒ `REJECTED_UNSUPPORTED_ALGORITHM`; name not registered ⇒ `REJECTED_MALFORMED`; registry missing or empty ⇒ `REJECTED_UNKNOWN_RULESET`
12. unparseable time, or `maxStalenessSeconds` not an integer or < 0 ⇒ `REJECTED_MALFORMED`
13. `checkedAt > at + S` ⇒ `INDETERMINATE_FUTURE_ANCHOR`
14. evidence supplied and any §5/§5a rule fails ⇒ the verdict named there
14a. `supersedes` present and any §5d rule fails ⇒ `INDETERMINATE_SUPERSESSION_UNVERIFIED`
15. `status ∈ {revoked, compromised, expired}` ⇒ `REVOKED` (freshness never rescues a denied key)
16. `status = unknown` ⇒ `INDETERMINATE_UNKNOWN_STATUS`
17. `status = suspended` ⇒ `INDETERMINATE_SUSPENDED`
18. `at > checkedAt + maxStalenessSeconds` ⇒ `STALE_KEY_STATUS`
19. no evidence supplied ⇒ `INDETERMINATE_EVIDENCE_NOT_SUPPLIED` (§5c)
20. otherwise ⇒ `FRESH_VALID`

## 7. Exit codes (for CLI / CI use)

`0` only for `FRESH_VALID`; `1` for any other verdict; `3` when the verifier cannot run at all (missing library, unreadable input). **"Cannot verify" is not "failed".**

## 8. What a conforming implementation must demonstrate

Run all 41 files in `fixtures/` and match every verdict in `expected.json` (21 possible verdicts); the pinned rule set must be present as `RULESET.json` (a missing or altered registry is itself a failed run: everything becomes `REJECTED_UNKNOWN_RULESET`). Then check that the checksum file for the packet is intact. A conforming implementation must produce the same verdicts in any language.

## 9. Known limits (do not paper over)

- Same-author portability is not independence; only an unrelated author's implementation counts as such.
- No slot exists for purpose, outcome evidence, accountable operator, or approver.
- The format judges key status; it never judges authorisation, effect, or liability.
- `ruleDigest` proves that the verifier and the signer hold the *same bytes* of a rule set. It does not prove that rule set is the right one for the jurisdiction, purpose, or time; choosing the registry is a trust decision outside this format.

