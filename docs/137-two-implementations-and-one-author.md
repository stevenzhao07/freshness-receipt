# A check that does not grade its own homework

`137-two-implementations-and-one-author.md` · 2026-12-02

The pin gate has an uncomfortable shape. `tools/check_evidence.py` writes the pins into the receipt
and then judges whether the receipt still matches. Its 4/4 self-test feeds synthetic receipts to
that same classifier. So when it is wrong, it is wrong on both sides at once and stamps itself.

No wording fixes that. The only honest move is a second implementation that does not share the
first one's code, and then to say plainly what two implementations do and do not buy.

## What the second implementation does

`tools/independent_pins.py` imports nothing from the repository. It walks the tree with its own
skip rules, recomputes the four group digests (`tools`, `reference`, `corpus`, and the two
`SPEC*.md` files), compares them against the receipt as published, checks the manifest in both
directions, and flips a byte in memory.

That last step is the one worth reading. A digest that only depends on *which files exist* would
still match after a file's content changed, and nothing would notice. Flipping one byte of the
first tool in memory, without touching the disk, must change the group digest; if it does not, the
gate is grading the file list rather than the bytes. It is 1 of 1 detected.

The first run of this script, on this repository, failed — usefully. It reported one file
present but unlisted, and `tools` pins that no longer matched. Both were true: the file was the
script itself, and the pins predated it. That is what a second implementation is for: the moment
it agrees on a tree nobody has re-pinned, it is not checking anything.

## What it does not buy

Two implementations, one author. C23 and C27 together say "two implementations agree on the same
bytes". They do not say "someone else checked", and `evidence/third_party/` remains empty. The
distinction is the same one this repository keeps making about the anchor: a signature proves who
said something, never that it is true.

## Why bother, then

Because the failure this gate exists to prevent is quiet. A stale receipt does not throw; it sits
there looking like evidence. Last time that happened, a receipt described a 89-blob tree while the
repository held 102 entries, in the one file meant to be the index of our honesty. One
implementation that both writes and judges will happily keep agreeing with itself through that.
Two that share no code are harder to fool together — not impossible, just harder, and the
difference is visible in the transcript rather than asserted in prose.

```
python3 tools/independent_pins.py   # manifest both ways, 4/4 pins, 1/1 tamper detected
python3 tools/check_evidence.py     # the gate that wrote them, 4/4 self-test
```

Both are steps in `tools/verify_all.py`.
