# freshness-receipt

Deterministic freshness-and-revocation receipts for agent credentials, plus a public
negative-control set that any outsider can run in about ten minutes.

This repository exists for one purpose: **to let a stranger check our claims without
trusting us.** Everything here is either a frozen artifact with a published hash, a
runnable checker, or a raw measurement log. Nothing here is a certification, and
nothing here has been verified by an unrelated third party yet.

## Start here

Every page in this repository can be reached from this list. If one of these links is dead,
so is the page it pointed at, and `tools/reachability.py` fails the build.

| Open | Why |
|---|---|
| [MINIMAL-DELIVERY.md](MINIMAL-DELIVERY.md) | The five steps that matter, if you read nothing else. |
| [EXTERNAL-CLAIMS.md](EXTERNAL-CLAIMS.md) | The twelve sentences that may be quoted in public, each with its status. |
| [SPEC.md](SPEC.md) | The frozen v5 specification (rule set `rf-4`). Start here if you want to judge the rule, not us. |
| [SPEC-v6.md](SPEC-v6.md) | The v6 draft: how the anchor becomes part of the signed core. |
| [CLAIMS.md](CLAIMS.md) | Every sentence we claim, each pointing at a command or a file. Two are explicitly not claimed. |
| [docs/README.md](docs/README.md) | Index of the working notes, English page plus Chinese original plus a machine-translation entry. |
| [docs/terms/README.md](docs/terms/README.md) | Index of the 21 term pages, one per verdict word. |
| [SHA256SUMS](SHA256SUMS) | Hashes of every file above. |
| [tools/verify_all.py](tools/verify_all.py) | The one command that runs the whole build. |
| [README.zh-CN.md](README.zh-CN.md) | The Chinese copy of this page. |

## What is in here

| Path | What it is |
|---|---|
| `SPEC.md` | The v5 receipt specification (rule set `rf-4`, 18,452 bytes). Frozen. Do not edit. |
| `CLAIMS.md` | The only sentences we claim, fifteen rows, each pointing at a command or a file that exists. Two rows are explicitly *not claimed*: third-party verification, and any statistical guarantee. Checked by `tools/check_claims.py`. |
| `corpus/traps.json` | 16 negative-control cases. Each is a reply that **must be refused**. |
| `corpus/keys.json` | The test key material the cases were signed with. Not secrets — public test vectors. |
| `corpus/semantic_registry.json` | One meaning per verdict word: 21 entries with definition, trigger, counterexample, family (PASS / REFUSE / DEFER), a resolvable `term_url`, and the anti-inflation translation rules. |
| `docs/terms/` | 21 term pages, one per verdict word, each with a stable URL — what it means, when it fires, a counterexample, and what it does **not** mean. |
| `tools/run_traps.py` | Language-agnostic judge harness: `--list`, `--reference`, `--verdicts`. |
| `tools/check_registry.py` | Machine check that the registry covers exactly the 21 verdicts, that every verdict has a resolvable term URL, and that no translation may turn a REFUSE or DEFER into PASS. |
| `tools/check_composition.py` | Composition invariant: loosen the verifier's policy (skew 300 s → 24 h) and no refusal or abstention may become `FRESH_VALID`. |
| `tools/abstention_counts.py` | Turns the 47-case corpus into four counted cells per implementation: decided-when-should-defer, deferred-when-decision-possible, same side wrong word, agree. No score, no threshold. |
| `corpus/equivalence.json` | Three equivalence classes (one per family), generated from the registry. Equivalence means *same effect, different reason* — never *same meaning*, and never across families. |
| `tools/translate.py` | Both directions. Outbound returns only `OK`, `REFUSED_LOSSY` or `REFUSED_UNVERIFIABLE`; a target with no word for unknown gets a refusal, not a `VALID`. Inbound reads a foreign `VALID` from a two-word source back as **unknown**, flagged `downgraded`. |
| `corpus/action_policy.json` | Three risk tiers ordered by **reversibility** (read-only, reversible write, irreversible) and four actions. Only PASS may `proceed`; an unknown can never become a proceed at any tier. No score, weight or threshold. |
| `tools/check_policy.py` | Five machine checks on that policy (PASS-only proceed, refusals never proceed, monotone across tiers, no degrade at irreversible, no numeric field) plus five injected violations that must be caught. |
| `tools/check_translation.py` | Nine controls: 21/21 outbound round trips preserve family, four outbound attacks must fail, and four inbound readings must never strengthen (lossy `VALID` → unknown, unknown word → unknown). |
| `reference/` | Our reference decider (`revfresh.py`) plus the frozen rule set it loads (`RULESET.json`). Included so `--reference` works with nothing else installed. |
| `evidence/` | Raw measurement output: two external model reviews, the gate-11 run, the link check, the claim check. |
| `docs/` | Working notes, English pages only: `116`-`119` measurement notes, `123` competitive snapshot, `124` cross-OS and harness self-check, `125` uncertainty and semantic consistency, `126` translation layer, `127` inbound reading, `128` risk tiers without a score. Chinese originals are in `docs/zh-CN/`, each page has a machine-translation entry in `docs/README.md`, and `tools/check_docs.py` fails the build if a public page contains CJK. |
| `SHA256SUMS` | Hashes of every file above. |

## Ten minutes, three commands

```bash
cd freshness-receipt               # run from the repository root
python3 tools/verify_all.py                          # one command: hashes + both modes, PASS/FAIL
python3 tools/run_traps.py --list                    # 16 cases, one line each
python3 tools/run_traps.py --verdicts your_out.json  # grade your own implementation
```

`tools/verify_all.py` checks every file against `SHA256SUMS` (tolerant of CRLF, so the same
command works on Windows, Linux and macOS), then runs `--reference`, the registry check, the
composition invariant, and — if present — `--verdicts` with the second implementation's 47
verdicts. It prints `PASS` or `FAIL` and exits accordingly.

`--reference` runs the bundled decoder (Python 3.8+, no third-party packages) and asserts that
every trap is refused **for the expected reason**, not merely refused. If a case comes back
`REJECTED_UNKNOWN_RULESET` while `reference/RULESET.json` is missing, that is a setup failure
and it will show up as a reason mismatch rather than a pass.
`--verdicts` takes a JSON array of `{caseId, verdict}` pairs produced by **your** implementation
and reports which cases your implementation wrongly accepted. This is the mode that matters:
it is how a third party grades themselves against us.

Run it from a clean directory. Two different code paths must agree before a result counts.

## What the 16 cases are for

Each trap is one specific way a freshness check can be fooled: a revoked credential that
still reads `valid`, a receipt signed by a key the issuer never authorised, a stale timestamp
inside the skew window, a key-id mismatch, a profile case that resolves against the wrong
key set, and so on. Sixteen is the union of what two independent language models wrongly
accepted when asked to judge 47 cases — they agreed on twelve of them and each contributed
unique misses.

The point of publishing them is that a false-accept here is not an opinion. Either the
implementation refuses or it does not.

## What has actually been measured

| Measurement | Result | Where |
|---|---|---|
| Negative controls, reference implementation | **16/16 refused** | `evidence/gate11_false_accept_results.json` |
| Negative controls, second (Node) implementation, 47 verdicts fed in | **16/16 refused** | same |
| External model review A (DeepSeek-V3) | 26/47 correct, 13 false accepts | `evidence/20261201T070857_aggregate.json` |
| External model review B (Qwen2.5-72B) | 19/47 correct, 15 false accepts | `evidence/20261201T071720_qwen_aggregate.json` |
| Combined false-accept rate | 28/94 = 29.8% | both files |
| Competitor citation reachability | 12/12 returned HTTP 200, content marker matched | `evidence/linkcheck_20261201.json` |
| Competitor wording spot check | 8/8 hit | `evidence/claimcheck_20261201.json` |
| Composition invariant (policy relaxed, 16 cases × 5 skew levels) | **80/80 stable**, no verdict escalated to `FRESH_VALID` | `tools/check_composition.py` |
| Term URLs resolvable, one per verdict | **21/21** | `tools/check_registry.py` |
| Translation layer, nine controls | **21/21 round trips preserve family; 4/4 outbound attacks blocked; 4/4 inbound readings conservative** | `tools/check_translation.py` |
| Decision policy, three tiers × 21 verdicts | **0 violations; 5/5 injected violations caught; 0 numbers anywhere** | `tools/check_policy.py` |

### The cell that matters: decided when the evidence was not there

`tools/abstention_counts.py` reports the 47 cases in four cells. Cell **A** — expected to
abstain, yet a determination was returned — is the failure this whole corpus exists to
prevent:

| Implementation | A decided-when-should-defer | B deferred-when-decision-possible | C same side, wrong word | D agree |
|---|---|---|---|---|
| DeepSeek-V3 (external) | **7** | 2 | 12 | 26 |
| Qwen2.5-72B (external) | **9** | 4 | 15 | 19 |
| Second implementation (Node, ours) | 0 | 0 | 0 | 47 |

The 7 and 9 cases are listed by id in `evidence/abstention_counts_20261201.json`. The Node
row is 47/47 by construction: same author, same rule set, another language. It shows the rule
set is re-computable, **not** that anyone outside has passed it.


## What this repository does NOT claim

- **Not "externally verified."** Zero unrelated third parties have run this corpus and sent
  back a receipt. The gap is the whole reason the corpus is public.
- **Not "we are ahead on statistical guarantees."** One of the competitors we checked
  (arXiv 2609.27814) already bounds its false-accept rate with conformal risk control.
  We have empirical counts. That is a real gap on our side and it is recorded in `docs/`.
- **Not a product.** No runtime enforcement, no registry, no scoring, no trust levels.
- **No legal or standards blessing.** Nothing here has been adopted by a standards body.

## Canonical artifact

The sealed distribution this repository mirrors is `freshness-receipt-v5.zip`:

```
size     111,034 bytes
sha256   d2a3b2bdadaa9bc844e357a4d3a519f5efb05d5a73437d33c6e88d5046d151ce
files    74 (70 covered by its internal SHA256SUMS)
```

That zip carries an OpenTimestamps proof (`.ots`, 910 bytes) which is **pending in four
calendars** as of 2026-12-01. Pending is not anchored. If the two ever disagree, the zip
wins and this repository is wrong.

`SPEC.md` here is byte-identical to the copy inside that zip. If you need to verify that,
hash it against `SHA256SUMS` and against the zip's own manifest.

## Has this been checked from the outside?

Once, anonymously, by the author. `evidence/repo_selfcheck_20261201.json` records a download
through `codeload` with no credentials, a hash check of all listed files, the
reference mode (16/16 refused, zero reason deltas), and the verdicts mode fed with the
second implementation's 47 verdicts (16/16 refused). The same file records a negative control
on the harness itself: delete `reference/RULESET.json` and the run turns into 11 reason
deltas and exit code 1, so a 16/16 is not something the harness can hand out blindly.

That run used an anonymous network path, **not an unrelated party**. No third-party receipt
exists yet.

## Licence

MIT. See `LICENSE`.
