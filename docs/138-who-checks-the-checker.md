# Who checks the checker

`138-who-checks-the-checker.md` · 2026-12-02

The sixteen negative controls answer "does the verifier refuse what it should". They say nothing
about the tools that do the asking. Each gate in this repository has its own self-test, but a
self-test is a fixed sample: it proves the gate agrees with its author on cases the author thought
of. The question a stranger would actually ask is narrower and harder — *if this gate's subject
were broken in the one way the gate exists to catch, would the gate notice?*

`tools/gate_mutations.py` asks exactly that, five times, in throwaway copies.

## The five breaks

| gate | the break | what it catches |
|---|---|---|
| `check_docs.py` | delete one `zh-CN` counterpart, leaving an English page unpaired | a translation page that silently disappears |
| `check_claims.py` | add a claim whose `check` points at a file that does not exist | a claim no reader can follow |
| `check_evidence.py` | flip one hex digit in a pinned group digest | a receipt drifting from the tree it names |
| `independent_pins.py` | the same flip on another group | the second implementation has the same blind spot |
| `check_claim_numbers.py` | raise one probe's expected number by one | a sentence that states a number its tool no longer prints |

All five are text-level: one line changed, visible in the diff, no cleverness. That is deliberate.
A sabotage nobody can read is indistinguishable from a bug in the harness.

## The baseline is half the evidence

The harness runs all five gates against an **untouched** copy first, and requires all five to pass
there. Without that step, "the gate failed after sabotage" could simply mean the copy was broken
from the start — which is precisely the mistake this repository keeps finding in other people's
suites, and once found in its own: the first version of this harness reported three gates
"ALREADY FAILING" because the working copy had a file not yet in the manifest and pins that
predated it. The harness refused to measure rather than counting those as successes.

Result on the current tree: baseline 17 of 17 pass, sabotage 17 of 17 refused, and the repository
itself was not touched — every edit lived in `tempfile.mkdtemp()` and was deleted afterwards.

## What this still is not

Five specific breaks, five refusals. It is not a proof that the gates catch *every* kind of
breakage, and it is not an independent party: the saboteur, the gates, and the author are the same
person. It closes one specific embarrassment — a gate that has never been seen to fail is
indistinguishable from a gate that cannot fail — and nothing more.

The honest summary line, then: this repository can now show a gate failing. Not "we are
trustworthy"; just that the checks are capable of saying no, and say it when broken.

```
python3 tools/gate_mutations.py   # 9/9 baseline pass, 9/9 sabotage refused
python3 tools/gate_coverage.py    # every step of verify_all.py has a name, none is silent
```

It is a step in `tools/verify_all.py`, and it copies the tree once per sabotage case, so it is
the slowest step — still a few seconds.

## The second version: coverage, and the hole it found

`gate_mutations.py` proves that the gates **it lists** refuse. It says nothing about whether that
list is the whole list. Append a step to `verify_all.py`, forget the sabotage case, and the
command stays green — that is exactly how a check quietly stops checking.

So `tools/gate_coverage.py` reads the rule set from `verify_all.py` itself, reads the sabotaged
set from `gate_mutations.py`, subtracts them, and demands a written reason for every leftover.
Every step is one of three things: *sabotaged* (a copy was broken and the gate refused),
*adversarial by design* (its whole subject is feeding known-bad receipts: `run_traps.py`,
`forge.py`, `mutate_all.py`, `check_anchor.py`, `run_traps_v6.py`, `mutate_v6.py`), or *meta*
(the two harnesses, which cannot certify themselves). Anything else is printed as SILENT and
the gate exits 1.

Adding the eight extra sabotage cases found a real defect, not a cosmetic one. `check_composition.py`
skipped any case whose corpus label was `FRESH_VALID` — and the corpus is the thing being tested.
Relabel one negative control as `FRESH_VALID` and it silently drops out of the invariant set:
80 checks become 75, the gate still passes, and the summary line still reads "PASS". The
sabotage case was written to do exactly that, and the gate **accepted** it.

The fix is small and is now permanent: a case labelled `FRESH_VALID` must actually verify as
`FRESH_VALID`, or it is reported as MISLABELLED. The label is no longer a free pass.

That is the value of the whole exercise, stated plainly: the harness was built to catch gates
that cannot fail, and the first thing it caught was one of the gates. The number in `CLAIMS.md`
went from "5 of 5" to "9 of 9" not because coverage improved on paper, but because one gate had
to be repaired before it could refuse.

## The third version: the top of the stack

Every gate can fail correctly and the command a stranger runs can still print PASS. The steps are
joined by `and ok` over a shared flag, and an early exit path can end the whole run before the last
step executes. So the harness now repeats its own treatment at the entry point: in a throwaway copy,
delete one `zh-CN` page, run `python3 tools/verify_all.py` there, and require a non-zero exit **and**
zero occurrences of the PASS line.

```
top: rc=1, remaining_pass_lines=0
```

The check is skipped when nested, because `verify_all.py` runs `gate_mutations.py`, and the harness
launching `verify_all.py` from inside that copy would be the same recursion that hung the previous
version for seven minutes. That the guard is needed at all is the honest part: this kind of
self-reference is not a thought experiment, it already happened once.

What is still not measured: two runs of this harness on the same commit are the same author on two
machines. Nothing here converts into a third-party receipt, and `CLAIMS.md` still carries zero
`THIRD-PARTY` rows.

## The fourth version: the harness on itself

The measuring device can lie without any gate being wrong, in two specific ways.

An **empty sabotage list** reads exactly like success: `0/0 gates failed when sabotaged` is
arithmetically a pass, and the first version of this file would have printed PASS on it. So a
case-count floor is now a hard refusal (fewer than five cases → exit 1). The floor is crude on
purpose: it cannot tell five good cases from five useless ones, and it does not claim to.

An **unnamed step** is the other way: add `run_script("does_not_exist.py")` to `verify_all.py`
and, before the coverage gate existed, nothing would have noticed. `gate_coverage.py` now refuses
it, and `gate_coverage.py`'s own presence in `gate_mutations.py` is checked, so the harness cannot
quietly drop the check that keeps it honest.

```
meta: empty_case_list rc=1, unnamed_step rc=1
```

Both numbers are measured by running the harness and the coverage gate inside throwaway copies of
this repository with those two breaks applied. Nothing here is asserted; it is executed.

What this still is not: a threshold cannot be a proof. Five cases is a floor, not a coverage claim,
and the six steps classified "adversarial by design" remain a judgement, not a measurement.

## The fifth version: the answer can be yes

Sixteen negative controls show the verifier refuses. A stub whose first line is `return REJECTED`
shows exactly the same thing and is worthless. Nothing in the repository tested the *yes*.

`tools/positive_controls.py` builds one receipt that satisfies every rule the verifier states —
fresh, anchored before the decision, correctly signed with the test key from `corpus/keys.json` —
and requires it to be accepted twice: once under the v5 rule set, once under v6, where the anchor
is a member of the signed core rather than a passenger beside it. It also counts the cases labelled
`FRESH_VALID` in both negative corpora and requires zero: if a negative-control case were labelled
golden, the "17 of 17 refused" score would be counting a case that was never meant to be refused.

```
positive: 2/2 accepted | 0 mislabelled golden case(s)
```

Building it caught a mistake worth recording: the first version reused the v5 evidence layout for
the v6 check and got `REJECTED_UNSIGNED_FIELD`. That refusal was correct — the anchor has to sit
inside the core for v6 — and it was this tool's own mistake, not the verifier's.

`gate_mutations.py` gained a matching sabotage: delete the test key from the corpus, and the
positive control must fail. 10 of 10 now.

What is still not here: a positive control proves the verifier can say yes to *one* receipt shape.
It does not prove the verifier says yes to everything it should, and it says nothing about the
six authority-free "adversarial by design" runners, which still have no positive control at all.

## The sixth version: where the yes is, runner by runner

`positive_controls.py` gave the reference verifier a positive side. The six runners whose job is to
refuse were still unexamined: a 100 % refusal rate and `exit(1)` on the first line read the same.

`tools/runner_controls.py` reads `corpus/runner_controls.json` and does two things. Every runner
must be in the ledger, and every runner marked *verified* is re-run on the spot with the line that
proves it accepts a control it must accept — if the ledger says yes and the output does not show it,
the gate exits 1.

```
runner controls: 3 verified | 3 declared absent | 0 problem(s)
```

Three are verified: `forge.py` (`positive: ok` before the thirteen attacks), `mutate_all.py`
(four equivalent time spellings, all accepted), `check_anchor.py` (five valid receipts anchor,
six forgeries do not). Three are recorded as having no positive control, each with the missing half
named: `run_traps.py` and `run_traps_v6.py` are comparators that assert no verdict of their own,
and `mutate_v6.py` simply never shows a v6 receipt it must accept. That last one is a gap written
down, not counted as covered — which is the only reason the line is worth anything.

`gate_mutations.py` now holds sixteen cases: make the ledger claim a control the runner never prints,
and the ledger gate must fail. 17 of 17.


## The doors in the harness

Every gate above can be made to fail. None of them was ever asked whether it can be
switched *off*. A gate that can be skipped by an environment variable is a gate with a door.

The harness already had one. `FR_NO_TOOL_PROBES=1` exists for a real reason: inside a
throwaway copy, one probe would start `gate_mutations.py`, which would start `verify_all.py`,
which would start it again - seven minutes of recursion before anyone understood why. The
fix was a switch, and a switch is exactly the kind of thing that quietly becomes a way to
skip the part that would have failed.

`tools/escape_hatches.py` counts them. It walks `tools/` and `reference/`, finds every read
of an environment variable, and requires each one to be declared in
`corpus/escape_hatches.json` with a role and a stated effect on the verdict. A read nobody
declared fails. A declaration the code no longer makes fails. So does a declaration with no
role written down.

```
hatches: 4 declared | 4 found | 0 undeclared | 0 stale
```

Then the part that makes the count worth something: in a throwaway copy, the first trap in
`corpus/traps.json` is relabelled `FRESH_VALID` - a break the entry command must catch - 
and all four doors are opened at once before `tools/verify_all.py` is run.

```
dynamic: rc=1 pass_lines=0 named_break=True steps=21
```

It still refuses, and it never prints its PASS line. A door that can hide a break would be
worse than the recursion it was introduced to stop; this is the cheapest way to know it
cannot.

`gate_mutations.py` now holds sixteen cases: delete one declared door from the ledger, leaving
an environment read nobody owns, and the hatch gate must fail. 17 of 17.


## Twenty-one words, all spoken

A verifier is not one answer, it is a vocabulary. The reference implementation can return
twenty-one distinct verdicts. The shipped corpus exercised **nine**: sixteen traps and their
v6 replay all refuse, so they speak only the refusal half. `FRESH_VALID`, `REVOKED`,
`INDETERMINATE_SUSPENDED`, `REJECTED_UNSUPPORTED_SCHEMA` and eight more were reachable in
the code and reached by no published case.

That is the quietest kind of gap there is. "17 of 17 refused" was true, green on two
machines, and said nothing at all about twelve branches.

The forty-one profile cases built for the v5 package - the ones that ran when the anchor
result was first published - now ship in `corpus/profile/`. Each states its own expected
verdict, including the supersession pair that needs its parent receipt passed in.

`tools/verdict_coverage.py` replays all of them and asks two questions:

```
cases: 41 profile case(s) agree 41/41
verdicts: 21 declared | 21 spoken | 0 missing | 0 unknown
```

Does every case still produce the verdict it claims - a corpus that has drifted from the
code is not a corpus? And does the union of what they produce equal the vocabulary the code
declares, in both the v5 and the v6 implementation? A word that can be returned and is
spoken by nothing is a branch nobody has checked; this gate refuses to let one exist.

`gate_mutations.py` now holds sixteen cases: delete the single case that speaks for
`INDETERMINATE_SUSPENDED`, and coverage must fail. 17 of 17.


## The numbers in the prose

Twice the sabotage list grew and a sentence in a page saying how big it was had to be found
and edited by hand. A hand-edited count is a count nobody checks, and the pages are the only
part of this repository no gate had ever read as data.

`tools/number_audit.py` reads README, CLAIMS and every page in `docs/` and `docs/zh-CN/`, picks
out the numbers that sit next to a countable noun - gates, steps, words, traps, files, rows,
terms, pages, profile cases - and compares each with the quantity recomputed from the
repository at run time.

```
audited: 6 number(s) next to a countable noun, across 44 page(s)
```

Six, not sixty. The rule is narrow on purpose: `3600` seconds of tolerance, a `2026` date and
a sha256 prefix are not counts of anything in this repository, and auditing them would be
noise dressed as rigour. What is audited is the class that goes stale.

Two exclusions are deliberate. Fenced blocks are skipped, because a terminal transcript left
in a page should keep the numbers it had at the time - rewriting it would be rewriting a
record. Zero is skipped, because "0/0 gates failed" is arithmetic about a broken harness, not
a claim about how many gates exist.

The gate also refuses to pass on an empty audit. A rewrite that turns every count into
spelled-out Chinese numerals would otherwise make this a green gate that checks nothing.

When it ran for the first time it found two stale sentences, both saying eighteen steps where
the command now runs twenty-three. That is the whole argument for the gate: the number had been
correct when it was typed, and every other gate stayed green while it rotted.

`gate_mutations.py` grew once more: write a page sentence claiming ninety-nine gates, and
the audit must fail. 17 of 17.


## One run is a rumour

Every number here is offered as something a stranger can recompute. That promise has a silent
precondition: recomputing it twice has to give the same answer. Until this version nobody had
checked, and a verifier whose output drifts between runs is not a record of anything - it is a
rumour with a hash attached.

`tools/determinism.py` copies the repository into two throwaway directories, runs the same
command list in each, and compares the printed output line for line after normalising only what
is legitimately machine-specific: absolute paths and timings.

```
copies: 2 | commands: 10 | failing: 0 | differing: 0
```

Ten gates, chosen because each of them prints a number somebody might quote: claim-number
probes, the prose audit, verdict coverage, gate coverage, the semantic registry, outbound
translation, the action policy, the second pin re-reader, and both trap runners.

The interesting failures are the ones it cannot blame on the network. Hash-randomised set
iteration, dict order that follows insertion, a locale that sorts differently, a `time.time()`
that leaked into a summary line - all of those show up here as two different records from two
identical copies.

It refuses to pass on a short list: if the command list shrank to two entries, "0 differing"
would be a claim about almost nothing.

`gate_mutations.py` gained the case that matters: patch one tool in the repository so it prints
a random number, and determinism must fail. That is the difference between a gate that
compares two copies and a gate that compares one copy to itself - the second kind passes
everything, forever. 17 of 17.


## The first ten minutes

A stranger's first ten minutes are spent copying the block headed "ten minutes, three commands"
and pressing enter. Until now nothing here had ever executed that block. It was prose that
looked like instructions, and it stayed green because the only gate that reads the page reads
it as prose - the counts next to nouns, not the commands in fences.

What that costs became concrete during this round: the third line, the one that grades the
reader's own implementation, answered a missing file with a Python traceback. A reader with no
file yet - which is every reader on their first minute - saw what looks like a crash in the
guide. It never showed up as a failure because nobody ran it.

So the loader is fixed first: a missing verdict file now prints one sentence and exits 2. A
usage error is a usage error, not a stack.

Then `tools/quickstart.py` makes the page a test target. It extracts every `python3 tools/...`
line inside a fenced block, and requires three things of each: it is declared in
`corpus/quickstart.json` with an expected exit code and an expected substring; the declaration
is still printed by the page; and, for the commands that are not the entry command, it is run
in a throwaway copy and must behave as declared.

```
commands: 3 declared | 3 found | 0 undeclared | 0 stale | 2 executed | 1 entry
```

The one exception is written down rather than implied: `tools/verify_all.py` is the command
currently running the gate, so re-running it inside a copy is recursion, not a promise to the
reader. Its role is `entry` in the ledger, and everything else in this run is what discharges
that promise.

`gate_mutations.py` gained the seventeenth case: add a line to the quickstart block that nothing
declares, and quickstart must fail. 17 of 17.


## The grader grades

The page offers `run_traps.py --verdicts your_out.json` as the way a third party grades their
own implementation. That is the single line a stranger is most likely to trust with a number
that matters to them - and nothing here had ever fed it a file that was wrong.

It turns out it could not have: the promise and the code disagreed about the shape of the file.
The README says a JSON array of `{caseId, verdict}` pairs. The code expected a dictionary keyed
by filename. Every reader who did exactly what the page asked got `AttributeError: 'list'
object has no attribute 'get'` - a stack trace, from the line the page told them to run.

Two things were fixed rather than documented around: the loader accepts both shapes, and a
malformed file answers with a sentence and exit code 2 instead of a traceback.

Then `tools/grade_controls.py` makes the grading path itself a control target. Four files, the
same command each time:

```
controls: 4 | cases per file: 16 | problems: 0
```

  * every case answered with its expected word: 16/16 refused, 0 false accepts, exit 0;
  * three traps answered `FRESH_VALID`: exactly 3 false accepts, exit 1;
  * four cases left out: exactly 4 counted as missing, exit 1;
  * truncated JSON: exit 2, one sentence, no stack.

A grader that answers "0 false-accept(s)" to everything is indistinguishable from a working
grader, and it is exactly the failure a rubber stamp has. `gate_mutations.py` now carries that
case: make the grading path accept everything, and this gate must fail. 17 of 17.
