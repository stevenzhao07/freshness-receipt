# 126 — Translation layer: what it takes for a meaning to survive

Outbound translation has exactly three outcomes: `OK`, `REFUSED_LOSSY`, `REFUSED_UNVERIFIABLE`.
The load-bearing case: a `DEFER` meeting a two-word target that has no word for unknown gets a
**refusal**, not `VALID`. Not knowing never becomes usable because the receiver lacks the word.

Equivalence classes are generated from the registry, one per family, and may never cross families.
Equivalence means *same effect for the receiver, different reason*, never *same meaning*. Two
implication edges are fixed: `EQ-DEFER -> not EQ-PASS`, `EQ-REFUSE -> not EQ-PASS`.

Measured (`tools/check_translation.py`): 21/21 verdicts round-trip with family preserved;
missing word 10/10 refused instead of collapsed; numeric target refused; stripped reason code
3/3 refused; an `INDETERMINATE_SUSPENDED` injected into `EQ-PASS` is caught by the equivalence
rule itself.

Still missing: a reverse map into a real standard vocabulary, a per-word v4 -> v5 drift table,
and any third-party receipt (zero to date).
