# 131 — SCITT names the same gap, and our own matrix names a second hole

Two things this round: the standards side moved under us, and a systematic mutation matrix found
something the hand-written attacks missed.

## The SCITT side has caught up to the thesis, and not to the code

`RFC 9942` (COSE Receipts) and `RFC 9943` (the SCITT architecture) are now published standards, so
receipts as a shape are settled. What is not settled is freshness. `draft-jones-scitt-pain-point-resolutions-00`
(November 2026) lists fifteen operational pain points and states one of them as:

> *proposes only that a verifier record the status-list fetch time **and the maximum staleness it
> accepted**, so that a result is never presented as current on the strength of a signature alone.*

That sentence is our whole position, written by someone else, in a working-group context — and
offered as a *proposal*, with "what gap remains" stated per pain point.
`draft-nobuo-scitt-composite-evidence-verification` goes further on vocabulary: its verification
result carries a `stale` outcome ("Evidence is older than the freshness rule allows"), a `freshness`
duration field, and a rule that a verifier which cannot check completeness SHOULD return unknown or
warning rather than pass. Its duration syntax is still a `TODO`.

So the gap we claim to fill is now named twice, independently: AIP V7 in the agent-identity family,
and the SCITT pain-point register. What neither has is a construction that runs. That is all we
have, and it is worth having.

What we must stop saying, and never said: we are not SCITT-conformant. Our receipt is not a COSE
receipt, `draft-jones` says its own companion profile "claims no conformance to RFC 9942 or 9943",
and the same is true of us at a different address.

## 97 single-field mutations, none accepted

`forge.py`'s thirteen attacks were written by me, which means they cover what I thought of.
`tools/mutate_all.py` does not choose: it walks every field of the compliant receipt, enumerates
values, **re-signs with the real key each time** (so the signature is always valid and only
semantic rules can stop it), and decides again.

- 97 mutations across status words, three time fields, the staleness window, digests, identifiers,
  algorithm, rules parameters, an undefined member, a forged signature, a wrong schema, and four
  evidence shapes.
- **Zero** were accepted.
- Four legitimate rewrites — the same instant spelled `+08:00` or `+00:00` instead of `Z` — were
  accepted, which is the point of testing them: the verifier compares instants, not strings.

The matrix also caught three things the hand-written attacks did not:

1. `issuer: ""` and `receiptId: ""` were accepted. An empty identity is not an identity; both are
   now `REJECTED_MALFORMED`.
2. `maxStalenessSeconds: "300"` (a string) was coerced to 300. Type confusions are how policies
   get rewritten silently; it is now `REJECTED_MALFORMED`.
3. Issuer authority is checked **only** when the key record lists `issuers`. With a key record that
   does not, any issuer string is accepted. The matrix therefore runs both cases: key with issuers
   plus a wrong issuer → `REJECTED_KEY_ID_MISMATCH`; the stated issuer → `FRESH_VALID`. The rule
   exists; it is opt-in by the key record, and that is how it is described now.

## The second hole: the anchor is a claim, not a proof

This one is worse than last round's window.

`evidence_digest` is computed over `evidence["core"]` — subject, status, observed time — **and nothing
else**. The anchor, the field that is supposed to establish "this evidence existed before the check",
is outside the digest and outside any signature. Changing the anchor from `09:00:05Z` to `09:00:04Z`
still verifies `FRESH_VALID`, because only the *ordering* of the anchor is checked, never its
*provenance*.

| anchor supplied | verdict |
|---|---|
| `09:00:05Z` (the one in the receipt) | `FRESH_VALID` |
| `09:00:04Z` (rewritten, same core) | `FRESH_VALID` |
| `08:00:00Z` (before the observation) | `INDETERMINATE_EVIDENCE_ANCHOR_BEFORE_OBSERVATION` |
| `09:30:00Z` (after the check) | `INDETERMINATE_EVIDENCE_NOT_ANCHORED_BEFORE_CHECK` |

So we enforce that the anchor is in the right *order*, and we do not enforce that anyone signed it.
Anyone who can hand the verifier an evidence object can pick the anchor time within that window.
The honest name for this is "the anchor is taken on trust from the caller".

Fixing it properly means the anchor must be a signed artifact — a timestamp from a log, or a Merkle
inclusion proof — carried in the digest. That is a v6 change: it alters the payload, so every
fixture in the corpus has to be re-signed, and `SPEC.md` stops matching the v5 sealed copy. It is
a decision for the owner of this repository, not a patch I take tonight. Until then C21 says the
anchor's own time is **not** authenticated.

## What changed in the claim sheet

- **C20** — 97 single-field mutations, none accepted; four equivalent time spellings, all accepted.
- **C21** — *NOT CLAIMED*: that the anchor's own time is authenticated. It is checked for order only.
- C19 (issuer-chosen window) stays NOT CLAIMED, unchanged.
