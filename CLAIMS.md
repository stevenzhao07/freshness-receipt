# Claims

Every sentence we would say about this repository, and exactly how a stranger can check it.
If a claim is not in this table, we do not claim it.

Two statuses are used and nothing else:

- **AUTHOR-RUN** — we ran it; the command is in the repo; you can rerun it and get the same answer.
- **THIRD-PARTY** — an unrelated party ran it and filed a receipt under `evidence/third_party/`.
  **No row carries this status.** The directory is empty, and that is stated here rather than hidden.

| id | claim | check | status |
|---|---|---|---|
| C1 | Sixteen receipts are refused, each for the exact expected reason, not merely refused | `tools/run_traps.py` | AUTHOR-RUN |
| C2 | A second implementation's 47 verdicts are refused on the same sixteen cases, with zero false accepts | `evidence/node_verdicts.json` | AUTHOR-RUN |
| C3 | The same file hashes and the same verdicts hold on Windows and Linux at the current version: every step of `verify_all.py` passes on both, and no file count is typed anywhere in the receipt | `evidence/pinned_cross_os_20261202.json` | AUTHOR-RUN |
| C4 | Loosening the verifier's policy from 300 s to 24 h never turns a refusal or an abstention into `FRESH_VALID` (80 checks) | `tools/check_composition.py` | AUTHOR-RUN |
| C5 | 21 verdict words, each with one meaning, one reason code and one resolvable term URL | `tools/check_registry.py` | AUTHOR-RUN |
| C6 | No translation mapping may turn a refusal or an abstention into an accept; injection is detected | `tools/check_registry.py` | AUTHOR-RUN |
| C7 | Outbound: 21/21 round trips preserve the family; four attacks (missing word, numeric target, stripped code, cross-family equality) all fail | `tools/check_translation.py` | AUTHOR-RUN |
| C8 | Inbound: a lossy source's `VALID` reads back as unknown, and an unknown word reads back as unknown | `tools/check_translation.py` | AUTHOR-RUN |
| C9 | A decision policy with three reversibility tiers contains no score, weight or threshold, and an unknown can never become "proceed" | `tools/check_policy.py` | AUTHOR-RUN |
| C10 | Two external models decided 7 and 9 cases whose evidence was insufficient ("decided when it should have abstained") | `evidence/abstention_counts_20261201.json` | AUTHOR-RUN |
| C11 | Two hosted models scored 26/47 and 19/47 against the same 47 cases; combined false-accept rate 28/94 | `evidence/20261201T070857_aggregate.json` | AUTHOR-RUN |
| C12 | Twelve competitor citations were machine-fetched and marker-checked (eleven here, one from a second machine) | `evidence/linkcheck_20261201.json` | AUTHOR-RUN |
| C13 | Public pages are English-only; Chinese lives in `.zh-CN` files with a machine-translation entry | `tools/check_docs.py` | AUTHOR-RUN |
| C14 | An unrelated third party has verified this corpus | `evidence/third_party` | NOT CLAIMED |
| C15 | This corpus bounds its false-accept rate with a distribution-free statistical guarantee | `tools/check_composition.py` | NOT CLAIMED |
| C16 | IETF `draft-prakash-aip-02` step V7 states bounded-staleness revocation cannot yet be implemented interoperably and that no known implementation performs it; six of our sixteen controls refuse exactly when the anchor does not bound the observation | `docs/129-competitor-refresh-20261202.md` | AUTHOR-RUN |
| C17 | Eleven further competitor and standards citations were machine-fetched on 2026-12-02 and marker-checked, 11 of 11 | `evidence/linkcheck_20261202.json` | AUTHOR-RUN |
| C18 | One compliant receipt is accepted (`FRESH_VALID`, 190 s remaining) and thirteen forgeries are refused by name, with zero accepted; two of them refuse earlier than we predicted and that is recorded, not tidied | `tools/forge.py` | AUTHOR-RUN |
| C19 | The issuer's staleness window is bounded by default | `tools/forge.py` | NOT CLAIMED |
| C20 | 97 single-field mutations of the compliant receipt are refused, zero accepted, and four equivalent time spellings (`+08:00`, `+00:00`) are accepted | `tools/mutate_all.py` | AUTHOR-RUN |
| C21 | The anchor's own time is authenticated in the default path | `tools/mutate_all.py` | NOT CLAIMED |
| C22 | With a third-party signed anchor (`verify_anchored`), five valid receipts return `FRESH_VALID_ANCHORED` and six anchor forgeries are refused, including the rewrite that used to pass | `tools/check_anchor.py` | AUTHOR-RUN |
| C23 | Every pinned evidence receipt still matches the `tools/`, `reference/`, `corpus/`, `SPEC.md` and `SPEC-v6.md` it was measured against, and no pinned receipt states a file count; the gate carries a 4/4 self-test and a live drift control | `tools/check_evidence.py` | AUTHOR-RUN |
| C24 | Every claim that states a number states the number its own tool prints, or — where the number describes a receipt — the count that receipt actually holds; claims carrying no probe are listed as unmeasured on every run and never counted as verified | `tools/check_claim_numbers.py` | AUTHOR-RUN |
| C25 | The sixteen negative controls, migrated so the anchor lives inside the signed core, are refused 17 of 17 with zero reason deltas against v5 | `tools/run_traps_v6.py` | AUTHOR-RUN |
| C26 | Six anchor rewrites on a v6 receipt are refused — unsigned edit, foreign secret, deletion, move back to the unsigned top level, wrong type, and a signed-but-late anchor — while an honest re-sign is still accepted, and the same unsigned edit verifies under v5 in the same run | `tools/mutate_v6.py` | AUTHOR-RUN |
| C27 | The pins in the published receipt recompute under a second implementation that imports none of the gate's code — four of four groups agree — while the manifest agrees in both directions (nothing listed but absent, nothing present but unlisted) and a single in-memory byte change is detected, one of one | `tools/independent_pins.py` | AUTHOR-RUN |
| C28 | Forty-five gates — documentation pairing, claim targets, evidence pins, the independent pin re-reader, claim-number probes, the semantic registry, outbound translation, the action policy, the verifier-policy composition guard, the positive control, the runner-control ledger, the environment-hatch audit, verdict coverage, the prose-number audit, determinism, the executed quickstart, the grading controls, the reuse guard itself, the manifest's other direction, the link audit, reachability, the tool ledger, the evidence ledger, the citation rescan, the public-claims list (two breaks apiece for the last two), and the entry page's own numbers (two breaks), and following the page as written (two breaks), the promise of an offline build (two breaks), the explanations for unmeasured claims (two breaks), and the addresses those explanations point at (two more), how long evidence may be quoted (two more), the order the records claim (two more), which numbers nobody quotes (two more), and whether the public list still says the same numbers (two more) — each pass on an untouched copy of this repository (45 of 45) and each fail when broken in the way that gate exists to catch (45 of 45), with every sabotage confined to a throwaway copy | `tools/gate_mutations.py` | AUTHOR-RUN |

C19 is the hole our own red team found on 2026-12-02: the staleness window is chosen by the issuer
and had no verifier-side ceiling, so a ten-year window verified as `FRESH_VALID` nine days later.
An opt-in `max_staleness_seconds` now caps it, but default behaviour is unchanged, so the row stays
NOT CLAIMED — a verifier that does not pass the argument is as exposed as before.

C21 is the second hole our own red team found, on the same day and a worse one: the evidence digest
covers only `evidence.core`, so the anchor — the field that is supposed to prove the evidence
existed before the check — is checked for *order* and never for *provenance*. Rewriting the anchor
within the window still verifies. Closing it means a signed anchor and a re-signed corpus, which is
a v6 decision, so the row stays NOT CLAIMED.

C22 is the repair path, not the repair: `reference/anchorv6.py` checks a third-party signature over
`{at, coreDigest, keyId}` and refuses the rewrite that used to pass, but it is a wrapper — the v5
payload, the sixteen traps and the sealed spec are untouched, and a verifier that does not call
`verify_anchored` is exactly as exposed as before. That is why C21 still reads NOT CLAIMED.

C25 and C26 are the structural version of that repair, and they are deliberately *not* written as
a repair of C21. v6 moves the anchor inside `core`, so the digest the signature covers finally
covers the anchor too; `tools/mutate_v6.py` prints both columns in one run, and the v5 column
still says `FRESH_VALID` for the unsigned rewrite. Three things that would be overclaiming, and are
therefore said plainly instead: (a) v6 is a **proposed** successor, supported by a fork, a migrated
corpus and two tools — it is not the default ruleset and no row says anyone else implements it;
(b) the protection v6 buys is the issuer's key, not immutability — an honest re-sign passes (case
T7), which is what makes "refused" mean "not by you" rather than "not at all"; (c) the anchor is
still the **issuer's signed claim**, not a third-party observation of that time, so the
independent-anchor path in C22 remains a path. `SPEC.md` was not touched: it is the normative v5
document and stays byte-identical to the sealed artifact, with the delta in `SPEC-v6.md`. Only the
HMAC vectors are migrated, because the Ed25519 test private keys are not in this repository — a
limitation stated in `SPEC-v6.md` §3 rather than discovered by a stranger.

C23 is a consistency claim, not an independence claim: it says the receipts we hold still describe
the code they name. Eleven older receipts carry no pins and are reported as a liability count on
every run rather than retro-fitted with today's digest — writing today's digest into a file measured
against an older tree would be the falsification this gate exists to prevent.

C24 closes the last place where this repository typed numbers instead of measuring them. C3 used to
read "89 blobs, 88 sums entries, identical eight steps" while the tree held 102 entries across twelve
steps — the same failure as the stale cross-OS receipt, and worse for sitting in the one file that is
supposed to be the index of our honesty. The numbers in the table now come out of the tools, and a
claim whose number has no probe is printed as unmeasured rather than assumed right.

C24 has two probe kinds and they are not equally strong. A `tool` probe reruns the thing that
prints the number, so a stranger can repeat it; a `file` probe only proves the receipt does not
contradict itself — its stated count must equal the rows listed beside it. Both catch a number that
outlived its evidence; neither turns a receipt into an independent measurement. The gate prints the
two counts separately for exactly that reason.

C27 exists because C23 had a shape problem no wording could fix: `check_evidence.py` writes the pins
and also judges them, so its 4/4 self-test only proves it agrees with itself on synthetic input.
`tools/independent_pins.py` is a second implementation that imports **none** of the gate's code:
it walks the tree with its own rules, recomputes the four group digests, compares them to the
published receipt, checks the manifest in both directions, and flips one byte in memory to prove
the digest is content-sensitive rather than file-list-sensitive. What it does not do is give
independence: both implementations, and the author, are the same party. C23 and C27 together say
"two implementations agree on the same bytes", not "someone else checked".

| C29 | The entry command itself fails on a broken copy: `verify_all.py`, run in a throwaway copy with one Chinese counterpart page deleted, exits non-zero and prints no PASS line (rc=1, 0 PASS lines) | `tools/gate_mutations.py` | AUTHOR-RUN |
| C30 | The harness and the coverage gate fail when sabotaged themselves: an emptied sabotage list and a step pointing at a gate that does not exist are both refused (rc=1, rc=1) | `tools/gate_mutations.py` | AUTHOR-RUN |
| C31 | A verifier that refuses everything scores the same as a correct one, so a positive control is required: a fresh, anchored, correctly signed receipt is accepted under both the v5 and the v6 rule set (2 of 2), and no negative-control corpus carries a case labelled FRESH_VALID (0 mislabelled) | `tools/positive_controls.py` | AUTHOR-RUN |
| C32 | The six refusal runners each state where their positive side is: three carry a control they must accept (forge, mutate_all, check_anchor), re-run and confirmed on every pass; three are recorded as having none, with the missing half named (3 verified / 3 absent) | `tools/runner_controls.py` | AUTHOR-RUN |
| C33 | Every environment variable the code can read is declared with a role, none is stale, and opening all of them at once on a copy whose first trap is mislabelled still makes the entry command exit non-zero with no PASS line (6 declared / 6 found / 0 undeclared) | `tools/escape_hatches.py` | AUTHOR-RUN |
| C34 | Every verdict the reference implementation can return is spoken by at least one published case that states it: forty-one profile cases replay to the verdict they claim, and the union covers all twenty-one words with nothing unknown (41/41 agree, 21 declared / 21 spoken / 0 missing) | `tools/verdict_coverage.py` | AUTHOR-RUN |
| C35 | Counts written in the pages are recomputed rather than retyped: every number that sits next to a countable noun in README, CLAIMS and the documentation pages equals the quantity read from the repository at run time, with a floor so an empty audit cannot pass by vacancy (6 audited across 46 pages) | `tools/number_audit.py` | AUTHOR-RUN |
| C36 | The record is one record: two clean copies of this repository, run side by side through the same ten-gate command list with only paths and timings normalised away, print the same output line for line (10 commands, 0 differing) | `tools/determinism.py` | AUTHOR-RUN |
| C37 | The quickstart is executed, not just printed: every command the README tells a stranger to run is declared with its expected exit code and output, every declaration is still printed by the page, and the two non-entry commands behave as declared in a copy (3 declared / 3 found / 0 undeclared / 0 stale / 2 executed / 1 entry) | `tools/quickstart.py` | AUTHOR-RUN |
| C38 | The grading path offered to strangers grades: the same `--verdicts` command is fed a correct file, three deliberate false accepts, four omissions and malformed JSON, and reports 0, then exactly 3, then exactly 4, and a usage error with no traceback (4 controls, 16 cases each) | `tools/grade_controls.py` | AUTHOR-RUN |
| C39 | One pass, one run: the entry command hands the claim probe the record it just produced instead of running the sabotage harness a second time, and the probe refuses that record unless its sums digest matches this tree, its gate counts equal the number of cases listed in the harness source, and it reaches the harness's own PASS line — a record claiming three cases against forty-five listed exits 1 (29 of 29, reused not re-run) | `tools/check_claim_numbers.py` | AUTHOR-RUN |
| C40 | The manifest is read in both directions: `check_sums` proves every listed file still hashes to what it says, `manifest_coverage.py` proves the other half — every file on disk is in the manifest, so no bytes sit outside every hash check. A page dropped into the tree that no manifest entry mentions is refused, and the gate fails loudly when run on a tree where its own entry is missing | `tools/manifest_coverage.py` | AUTHOR-RUN |
| C41 | Every relative link in every page resolves to something that exists: `link_audit.py` reads all pages, strips fenced code and inline code so examples are not counted, treats an absolute link back into this repository as an internal link, and refuses below a floor of thirty internal links so that "nothing broken" cannot mean "nothing linked". Today: 73 internal links, 0 broken, 21 external not audited here | `tools/link_audit.py` | AUTHOR-RUN |
| C42 | Every page can be arrived at: `reachability.py` starts at `README.md`, follows only real internal links, and requires every `.md` in the repository to be reached — no exemption list, because a page that should not be linked should not be a page. Before this version the answer was 1 of 67; the front page now carries a contents block and `docs/terms/README.md` indexes the term pages, so the count is 72 of 72 with 0 orphans | `tools/reachability.py` | AUTHOR-RUN |
| C43 | Every tool in `tools/` belongs to the build: run by the entry command, sabotaged in a throwaway copy, imported by another tool, or declared in `corpus/tool_roles.json` with what it produces and where that output is frozen. A script dropped into `tools/` that nothing runs, nothing breaks and no ledger names is refused. On this tree: 40 tools on disk, 32 run, 7 declared as generators or the entry point, 0 unowned, 0 stale | `tools/tool_coverage.py` | AUTHOR-RUN |
| C44 | Every file in `evidence/` is accounted for: read by a tool, cited by a page, or declared in `corpus/evidence_roles.json` as a raw input, an outside-tool input, or a record superseded by a named successor. Before this gate the survey found 7 records cited nowhere and opened by nothing, two of them older cross-OS self-checks carrying counts from a previous tree. A receipt dropped into `evidence/` that no gate opens, no page cites and no ledger declares is refused. On this tree: 18 receipts, 5 opened by a tool, 11 cited by a page, 7 declared, 0 orphan, 0 stale | `tools/evidence_coverage.py` | AUTHOR-RUN |
| C45 | Every competitor and standards citation this repository leans on was refetched on 2026-12-02: 23 sources answered 200, all 23 still contained the exact marker recorded earlier, and each record now keeps the quote with 120 characters on either side plus the sha256 of the body received. A rescan record that swaps a quote for a weaker one, that disagrees with its own counts, or that leaves a URL off the page that discusses it, is refused. One source (`docs.gaia-x.eu`) timed out again and is not in the record | `tools/citation_rescan.py` | AUTHOR-RUN |
| C46 | The twelve sentences that may be quoted in public are the same rows as `CLAIMS.md`, under the same ids and the same statuses, and the entry path is short: five steps, each naming a file that exists or a tool that `verify_all.py` runs. A public list that drifts from the checked table, that marks anything THIRD-PARTY while `evidence/third_party/` is empty, or that grows past sixteen rows, is refused | `tools/external_claims.py` | AUTHOR-RUN |
| C47 | The entry page and the build agree on numbers that no other gate counts: five steps in prose equal five step headings, "forty-two gates" equals the number of `ok = ...` steps in `tools/verify_all.py`, every tool the page names exists and is actually run, and the one command that needs a network says so. Shrink the page by a step, or by one gate, and it is refused | `tools/entry_path.py` | AUTHOR-RUN |
| C48 | The entry page works when followed, not merely when read: `tools/entry_run.py` copies the repository, runs the first command for real, reuses the copy log for any command step one already ran, skips the one that needs a network and checks the page says so, and refuses if any command on the page ends in FAIL. Reorder the network flag, or drop the sentence that says a network is needed, and it is refused | `tools/entry_run.py` (two breaks in `tools/gate_mutations.py`) | AUTHOR-RUN |
| C49 | The page says the path needs no account, no network and no secret, and the build keeps that promise: every tool `verify_all.py` runs is read with an AST scan, the only one that can reach the network carries a `--fetch` flag the build never passes, and it passes when run without that flag. Give a build step an `import urllib.request`, or leave a key path inside a tool, and it is refused; the scanner and the sabotage harness are exempt from the literal scan because they write those words by definition, and every other tool is not | `tools/offline_build.py` (two breaks in `tools/gate_mutations.py`) | AUTHOR-RUN |
| C50 | A claim nobody measures still says why: every row of `CLAIMS.md` without a probe carries a sentence of at least eight words in `corpus/claim_reasons.json`, no such sentence is a placeholder, and no sentence outlives the gap it was written for — a reason for a claim that already has a probe is refused, and so is a claim left silent | `tools/unmeasured_claims.py` (two breaks in `tools/gate_mutations.py`) | AUTHOR-RUN |
| C51 | A reason carries an address: every unexplained claim's `where` list names at least one path inside this repository, each path exists, no path is `.gitkeep` dressed up as evidence, and a path that is the third-party inbox is still empty — so the day a receipt arrives, the sentence that says none has must change | `tools/reason_grounds.py` (two breaks in `tools/gate_mutations.py`) | AUTHOR-RUN |
| C52 | Evidence has a shelf life: every file under `evidence/` is dated in `corpus/evidence_shelf.json`, the date agrees with the file's own name or body where one exists, nothing is future-dated, and nothing may be quoted past a declared 120-day shelf — so a record that has aged out makes the build red instead of being quoted forever | `tools/evidence_shelf.py` (two breaks in `tools/gate_mutations.py`) | AUTHOR-RUN |
| C53 | The records are in the order they claim: no evidence file is newer than the receipt that pins it, the receipt is not future-dated, and any two records whose names differ only by a date suffix are strictly ordered — every file can be legal on its own while the timeline is false | `tools/chronology.py` (two breaks in `tools/gate_mutations.py`) | AUTHOR-RUN |
| C54 | The reverse of the number check: every gate the build runs has its number quoted by some probe, or is declared in `corpus/number_roles.json` with a reason eight words long; a declaration for a gate that is already quoted or that does not exist is refused, and the declared list may not reach half the build | `tools/number_quotes.py` (two breaks in `tools/gate_mutations.py`) | AUTHOR-RUN |
| C55 | The public list and the table it summarises agree number for number: every number in `EXTERNAL-CLAIMS.md` appears in the `CLAIMS.md` row of the same id, words and digits are normalised to the same integer, dates are excluded because they are facts rather than counts, and before this gate four public sentences were still quoting counts from earlier versions | `tools/external_numbers.py` (two breaks in `tools/gate_mutations.py`) | AUTHOR-RUN |
C28 turns the question asked of C27 onto every gate: *who checks the checker?* The sixteen
negative controls measure the verifier; `tools/gate_mutations.py` measures the gates. In a
throwaway copy it breaks each gate in the one way that gate exists to catch — delete a `zh-CN`
page, add a claim pointing at a file that is not there, flip a hex digit in a pinned digest (twice,
for the two implementations), raise a probe's expected number by one — and requires each gate to
exit non-zero. It first runs all five against an untouched copy, so "it failed after sabotage" can
never be a copy artefact. What this does not do is prove the gates catch *every* kind of breakage:
five specific breaks, five refusals, no generalisation.

C14 has no receipt. C15 is a claim four checked competitors can now make — conformal risk control
over agent actions (arXiv 2604.09155), role-stratified certification (arXiv 2607.24343), a
conformalized abstention policy (PMLR v304), and selective fact-checking coverage (arXiv 2607.18240)
— and we cannot; we have 47 empirical cases and no guarantee. C16 is the one direction where a
standard names an unimplemented step and our corpus implements it; it says nothing about being
ahead on guarantees, scoring, or adoption, because we are not.

C29 asks the same question about the top of the stack. Every gate above could refuse correctly and the command a stranger actually runs could still print PASS, because the steps are joined by `and ok` and one early `sys.exit` path could swallow the rest. So the harness repeats its own treatment at the entry point: delete one `zh-CN` page in a throwaway copy, run `python3 tools/verify_all.py` there, and require both a non-zero exit and zero occurrences of the PASS line. Skipped when nested, or the harness inside verify_all would launch another verify_all — the same recursion that hung the previous version for seven minutes.

C30 turns the treatment on the harness itself. Two ways a measuring device lies without any gate being wrong: an empty sabotage list (0 of 0 refused reads exactly like success, and the first version of this file would have printed PASS on it), and a step added to `verify_all.py` that no sabotage case knows about. Both are now refused: fewer than five sabotage cases is a failure, and an unnamed step makes `gate_coverage.py` exit 1. The threshold is crude on purpose — it cannot tell five good cases from five useless ones, and it does not pretend to.

C31 is the one claim in this file that is about the answer being *yes*. Sixteen negative controls prove the verifier can refuse; a stub whose first line is `return REJECTED` proves the same thing and is worthless. So the same key, the same rule set, and a receipt that is fresh, anchored and correctly signed must be accepted — once under the v5 rules, once under the v6 rules where the anchor is inside the signed core. Both are accepted. The corpus labelling is checked in the same breath: if a negative-control case were labelled `FRESH_VALID`, the "17 of 17 refused" score would be counting a case that was never meant to be refused.

C32 is a ledger rather than a claim about quality. The six runners whose work is to refuse are now listed one by one, and each is either *verified* — the harness re-runs it and requires the line that shows a control it accepts — or *absent*, with a sentence naming which half is missing. Three are verified (`forge.py`, `mutate_all.py`, `check_anchor.py`); `run_traps.py` and `run_traps_v6.py` are comparators that assert no verdict of their own, and `mutate_v6.py` genuinely has no accepted-case demonstration. The last one is a gap in the file, written down rather than counted as covered.

C33 is about the doors in the harness itself. `FR_NO_TOOL_PROBES` was added in an earlier version purely to stop a nested run from starting itself forever, and it was never asked a second question: can a switch like that be used to skip the part that would have failed? `tools/escape_hatches.py` scans `tools/` and `reference/` for every environment read, requires each one to be declared in `corpus/escape_hatches.json` with a role and a stated effect on the verdict, refuses a stale declaration, and then - at the top level only - breaks one trap in a throwaway copy, opens all four doors at once, and runs the entry command. It still exits non-zero and never prints the PASS line. Four declared, four found, zero undeclared.

C34 is about the branches nobody had walked. The reference verifier can return twenty-one distinct verdicts; the shipped corpus exercised nine of them, because sixteen traps and their v6 replay all say "refused". `FRESH_VALID`, `REVOKED`, `INDETERMINATE_SUSPENDED`, `REJECTED_UNSUPPORTED_SCHEMA` and eight others were reachable in the code and reached by no published case - and "17 of 17 refused" says nothing about them. The forty-one profile cases built for the v5 package are now shipped in `corpus/profile/`, each stating its own verdict; `tools/verdict_coverage.py` replays all of them, requires 41 of 41 to still agree, and requires the union of what they produce to equal the vocabulary the code declares, in both implementations. Twenty-one of twenty-one, nothing unknown.

C35 is about the numbers in the prose, which are the least checked thing here. Twice the sabotage list grew and a sentence saying how big it was had to be found and edited by hand; a hand-edited count is a count nobody checks. `tools/number_audit.py` reads README, CLAIMS and every documentation page, picks out numbers that sit next to a countable noun (gates, steps, words, traps, files, rows, terms, pages, profile cases), and compares each with the quantity recomputed from the repository at run time. It skips fenced blocks on purpose: a terminal transcript left in a page should keep the numbers it had then, and rewriting it would be rewriting a record. It also refuses to pass on an empty audit, so a rewrite that removes every checkable count cannot turn the gate green by vacancy.

## How this table is checked

`python3 tools/check_claims.py` parses this file and verifies that every `check` cell points at
a file that exists, that every tool named is actually executed by `tools/verify_all.py`, and that
no row is marked THIRD-PARTY while `evidence/third_party/` is empty. A claim added here without
a working command fails the build.

