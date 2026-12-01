# The smallest thing a stranger has to read

This repository has grown to sixty-odd pages. Nothing here is more important than the five steps below, and nothing below needs an account, a network, or a secret.

**Step one — get a copy and run the whole build.**

```
git clone https://github.com/stevenzhao07/freshness-receipt
cd freshness-receipt
python3 tools/verify_all.py
```

One command runs forty-two gates. It prints `PASS - repository verifies on this machine` only if every one of them passed. Nothing is downloaded, nothing is asked of the caller.

**Step two — read what the machine actually decides.**

`SPEC.md` is the rule book, eighteen thousand bytes of it, and `reference/RULESET.json` is the same rule set in the form the code eats: twenty-one verdict words, four algorithms, one status vocabulary. Where the two disagree, the build fails; that is checked, not promised.

**Step three — read what is claimed, and with what status.**

`CLAIMS.md` lists every claim this project makes. Each row carries a pointer to the tool or record that measures it, and a status. `AUTHOR-RUN` means the author ran it and the build re-derives the number. `NOT CLAIMED` means the thing a reader might expect is missing on purpose. There are no rows marked `THIRD-PARTY`, because no unrelated party has sent a receipt back yet.

**Step four — say only what may be said aloud.**

`EXTERNAL-CLAIMS.md` is the short list that may be quoted in public, with the same statuses as `CLAIMS.md` and no claim that is not already in it. A sentence that is not on that list is not something this project claims.

**Step five — check three things a stranger can check alone.**

```
python3 tools/citation_rescan.py --fetch     # refetch 23 sources, compare body hashes
python3 tools/gate_mutations.py              # break each gate in a throwaway copy; each must refuse
python3 tools/independent_pins.py            # recompute the pins with code that shares none with the gate
```

The first needs a network; the other two do not. All three print a single summary line and an explicit `PASS` or `FAIL`, and none of them asks the reader to trust a number that they cannot recount.

That is the whole entry path: one clone, one command, two documents, three checks. Everything else in `docs/` is a working note, useful when something here breaks, inessential when nothing has.
