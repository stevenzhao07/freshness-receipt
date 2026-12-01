# What may be said aloud

Twelve claims are quotable in public. Every one of them is also a row in `CLAIMS.md`, under the same id and the same status, and `tools/external_claims.py` fails the build if the two lists ever disagree. A sentence that is not on this list is not a claim this project makes, however plausible it sounds.

| id | say it like this | status |
|---|---|---|
| C1 | Sixteen negative-control receipts are refused, each for the exact expected reason, not merely refused | AUTHOR-RUN |
| C2 | A second implementation's forty-seven verdicts are refused on the same sixteen cases, with zero false accepts | AUTHOR-RUN |
| C5 | Twenty-one verdict words, each with one meaning, one reason code and one resolvable term URL | AUTHOR-RUN |
| C11 | Two hosted models scored 26/47 and 19/47 against the same forty-seven cases; combined false-accept rate 28/94 | AUTHOR-RUN |
| C17 | Eleven further competitor and standards citations were machine-fetched on 2026-12-02 and marker-checked, eleven of eleven | AUTHOR-RUN |
| C28 | Every gate in this build is broken on purpose inside a throwaway copy, and every break is refused: forty-five gates, forty-five refusals | AUTHOR-RUN |
| C41 | Every relative link in every page resolves: seventy-three internal links, zero broken | AUTHOR-RUN |
| C42 | Every page can be arrived at from the front page: seventy-two pages, zero orphans | AUTHOR-RUN |
| C43 | Every script in `tools/` belongs to the build: run, sabotaged, imported, or declared — nothing unowned | AUTHOR-RUN |
| C44 | Every record in `evidence/` is read by a tool, cited by a page, or declared as superseded | AUTHOR-RUN |
| C45 | Twenty-three competitor and standards citations were refetched on 2026-12-02; all twenty-three still contained the quoted words, and each record now carries the quote's neighbourhood and the body's sha256 | AUTHOR-RUN |
| C14 | Nothing. No unrelated third party has run this build and sent back a receipt, so third-party confirmation is not claimed | NOT CLAIMED |

## How to read the statuses

- `AUTHOR-RUN`: the author ran it, the build re-derives the number on every run, and a stranger can re-derive it too. It is not independent confirmation; it is a number that survives being recounted.
- `NOT CLAIMED`: the expected, missing thing. C14 is the only entry here, and it is here on purpose: two machines and two networks are still one operator.

## What the list deliberately leaves out

The competitive reading, the design argument, and the "why this and not that" belong in `docs/`. They are not claims, they cannot be counted, and putting them on a quotable list would launder opinion into measurement. Say them as opinion, or not at all.
