# 127 — Inbound reading: a foreign `VALID` is not automatically usable

Outbound we know what we mean; the risk is loss. Inbound we do not know what the other side
means; the risk is gain. An older implementation with only `VALID / INVALID` may already have
folded its "unknown" into `VALID`.

Two rules, in code: a source vocabulary declared lossy maps its `VALID` to **DEFER**; a word
absent from the source vocabulary maps to **DEFER**, never guessed into PASS. The result carries
`downgraded` so the conversion is auditable rather than silent.

Measured: `three_word` `VALID` -> PASS (`dowgraded=false`); `binary_legacy` `VALID` -> DEFER
(`dowgraded=true`); `binary_legacy` `INVALID` -> REFUSE; an unknown word `MAYBE` -> DEFER.

What this cannot do: if we do not know which vocabulary the other side uses, the only safe
reading is the worst one, which means everything reads as unknown. Distinguishing them requires
the other side to declare its vocabulary — an agreement, not a technique. Representing a family
by one word also compresses 10 refusal reasons into one, so inbound results answer "may this
be used" and not "why not".
