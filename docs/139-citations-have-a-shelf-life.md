# Citations have a shelf life

A competitor citation is two facts wearing one coat: *the page answered today*, and *the page still says the thing I quoted*. Most of this repository's evidence files record only the first fact. `evidence/linkcheck_20261201.json` and `evidence/linkcheck_20261202.json` each store a URL, an HTTP status, and a short marker string, and nothing else. If the page is rewritten tomorrow, the marker may survive as a table-of-contents entry while the sentence it was standing in for is gone, and no tool here would notice.

So on 2026-12-02 this repository refetched every competitor and standards source it leans on, kept the byte-level fingerprint of the body it received, and wrote down the sentence each claim rests on with 120 characters on either side.

## What was done on 2026-12-02

Twenty-three sources were fetched again over direct HTTPS from one desktop with no proxy. Every one answered 200. Every one still contained the exact marker recorded earlier. The record is `evidence/citation_rescan_20261202.json`; each row is one source, with:

- `url`, `status`, `bytes`, `fetched_at` — what was asked and what came back;
- `sha256` — the fingerprint of the whole body received that minute;
- `marker` and `window` — the quoted string, plus 120 characters either side, so a reader without a network can see the sentence in its own context;
- `prior` — the earlier evidence file this row is re-checking, so a reader can line the two up.

The bodies themselves are not committed. Twenty-three bodies, several of them multi-megabyte PDFs, would double the size of this repository, and a committed copy of someone else's page is a worse citation than a fingerprint of it. What is committed is the part a reader needs: the sentence, its neighbourhood, and a hash that an outsider with a network can recompute.

## What the check enforces

`tools/citation_rescan.py` runs offline, so `verify_all.py` can carry it. It rejects a rescan record that:

1. is too short to be a rescan (fewer than twenty rows), has duplicate ids, a `sha256` that is not 64 hex characters, a window longer than the 420-character cap, a `marker_found` that disagrees with whether a window was stored, or a `fetched_at` that is not an offset-qualified ISO timestamp;
2. disagrees with itself — the four summary numbers must equal what counting the rows gives;
3. **swaps a quote**: every `marker` must be byte-identical to the marker recorded for the same id in its `prior` file, and the `url` must match too. Re-scanning is allowed to tell you the page changed. It is not allowed to quietly pick a weaker sentence and call it the same citation;
4. leaves a URL off the page: every URL in the record must appear on this page, so the record cannot grow a source that nothing discusses;
5. claims a citation is still good when it is not — if any row has `marker_found: false`, the check fails outright rather than reporting a partial pass.

`--fetch` is the outsider's half: it refetches every URL, recomputes the hash, and prints which bodies have changed since 2026-12-02. It is not part of `verify_all.py`, because a check that needs a network is a check that fails for reasons of its own.

## What this does not prove

- **A marker is not a meaning.** Several of the recorded markers sit in a table of contents (`Step V7: Revocation with Bounded Staleness`). The check proves the page still contains those words. It does not prove those words still mean what the claim says they mean, and it cannot: that is a reading, and reading is not a hash.
- **A hash binds bytes, not truth.** A matching `sha256` means the page has not been rewritten since the fingerprint. A page can be rewritten between two rescans and rewritten back.
- **Eleven sources, one network, one operator.** Both the first check and this rescan ran from the same desk. This is a replay, not an independent confirmation; claim C14 on third-party receipts is still not claimed.
- **One source stays uncaught.** `docs.gaia-x.eu` timed out again on 2026-12-02 and is not in the record; it was reachable from a second machine in an earlier round, and this page does not pretend otherwise.

The honest summary: this round turned "I once saw that sentence" into "here is the sentence, here is its neighbourhood, here is the fingerprint of the page that carried it, and here is the command that will tell you if the page moves". That is a smaller claim than "the citation is verified", and it is the one that can be replayed without trusting the author.

## The twenty-three sources, refetched 2026-12-02

| id | what it is | URL refetched today | re-checks |
|---|---|---|---|
| `aip-02` | IETF draft, agent identity protocol | https://www.ietf.org/archive/id/draft-prakash-aip-02.txt | `evidence/linkcheck_20261202.json` |
| `agtp-trust-00` | IETF draft, agent trust | https://www.ietf.org/archive/id/draft-hood-agtp-trust-00.txt | `evidence/linkcheck_20261202.json` |
| `attp-01` | IETF draft, agent trust protocol | https://www.ietf.org/archive/id/draft-sharif-attp-01.txt | `evidence/linkcheck_20261202.json` |
| `apki-00` | IETF draft, agent PKI | https://www.ietf.org/archive/id/draft-sharif-apki-agent-pki-00.txt | `evidence/linkcheck_20261202.json` |
| `saber` | arXiv, security benchmark for agents | https://arxiv.org/abs/2605.18792 | `evidence/linkcheck_20261202.json` |
| `riskeval` | arXiv, agent risk evaluation | https://arxiv.org/abs/2601.07767 | `evidence/linkcheck_20261202.json` |
| `ece` | arXiv, evidence and claims | https://arxiv.org/abs/2607.18240 | `evidence/linkcheck_20261202.json` |
| `ears` | arXiv, agent runtime safety | https://arxiv.org/abs/2606.18668 | `evidence/linkcheck_20261202.json` |
| `cora` | arXiv, runtime guardrails for GUI agents | https://arxiv.org/abs/2604.09155 | `evidence/linkcheck_20261202.json` |
| `rolecrc` | arXiv, role and capability control | https://arxiv.org/abs/2607.24343 | `evidence/linkcheck_20261202.json` |
| `cap` | arXiv, capability attestation | https://proceedings.mlr.press/v304/tayebati26a.html | `evidence/linkcheck_20261202.json` |
| `kiliram-agent-trust-auth-framework-00` | IETF draft, agent trust and authorisation | https://www.ietf.org/archive/id/draft-kiliram-agent-trust-auth-framework-00.txt | `evidence/linkcheck_20261201.json` |
| `somoza-atn-agent-trust-negotiation-01` | IETF draft, agent trust negotiation | https://www.ietf.org/archive/id/draft-somoza-atn-agent-trust-negotiation-01.txt | `evidence/linkcheck_20261201.json` |
| `khera-aurora-00` | IETF draft, agent identity | https://www.ietf.org/archive/id/draft-khera-aurora-00.txt | `evidence/linkcheck_20261201.json` |
| `duda-agent-id-framework-00` | IETF draft, agent identity framework | https://www.ietf.org/archive/id/draft-duda-agent-id-framework-00.html | `evidence/linkcheck_20261201.json` |
| `cui-dmsc-agent-cdi-00` | IETF draft, agent credential interchange | https://www.ietf.org/archive/id/draft-cui-dmsc-agent-cdi-00.txt | `evidence/linkcheck_20261201.json` |
| `das-causal-semantic-handoff-diagnostics` | IETF draft, semantic handoff diagnostics | https://datatracker.ietf.org/doc/draft-das-causal-semantic-handoff-diagnostics/ | `evidence/linkcheck_20261201.json` |
| `arxiv-2606.28733v2-html` | arXiv, agent accountability | https://arxiv.org/html/2606.28733v2 | `evidence/linkcheck_20261201.json` |
| `arxiv-2609.27814v1-abs` | arXiv, agent provenance | https://arxiv.org/abs/2609.27814v1 | `evidence/linkcheck_20261201.json` |
| `noa-scitt-ai-agent-receipt-00` | IETF draft, SCITT receipts for agent actions | https://www.ietf.org/archive/id/draft-noa-scitt-ai-agent-receipt-00.txt | `evidence/linkcheck_20261201.json` |
| `lemonnier-scitt-decision-provenance-00` | IETF draft, SCITT decision provenance | https://www.ietf.org/archive/id/draft-lemonnier-scitt-decision-provenance-00.txt | `evidence/linkcheck_20261201.json` |
| `mih-scitt-agent-action-capsule-06` | IETF draft, SCITT action capsules | https://datatracker.ietf.org/doc/draft-mih-scitt-agent-action-capsule/06/ | `evidence/linkcheck_20261201.json` |
| `raskar-scitt-agent-provenance-00` | IETF draft, SCITT agent provenance | https://www.ietf.org/archive/id/draft-raskar-scitt-agent-provenance-00.html | `evidence/linkcheck_20261201.json` |

Each row above is one entry of `evidence/citation_rescan_20261202.json`; the `re-checks`
column says which earlier evidence file recorded the same marker for the same URL.
