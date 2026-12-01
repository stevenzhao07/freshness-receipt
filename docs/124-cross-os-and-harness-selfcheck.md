# 124 — Cross-OS recomputation, and controls on the harness itself

Six increments landed in this round, each one found by actually running the thing.

First batch (`8b0a6e7c`): `--reference` failed to load its rule set from `reference/` and
16/16 came back `REJECTED_UNKNOWN_RULESET` — refused, but for the wrong reason, the most
dangerous kind of green. Paths now resolve three layouts; `reference/RULESET.json` is shipped
(2,330 B, `rf-4`); in `--reference` mode a reason mismatch is a failure. Chinese filenames
became ASCII slugs because `bsdtar` mangled them into mojibake on Windows.

Second batch (`ac222b7b`): a zero-credential clone on a Linux host (Python 3.12.11, git 2.34.1)
found a trailing CRLF in `SHA256SUMS`; `sha256sum -c` reported `'tools/run_traps.py\r': No such
file`. Emitted LF only, and the parser normalises line endings.

Three harness self-checks, same corpus, three breakages, all red: delete `RULESET.json` -> 16/16
still refused but 11 reason deltas, rc=1; append one byte to `SPEC.md` -> hash mismatch, rc=1;
inject a `REJECTED_KEY_ID_MISMATCH -> FRESH_VALID` mapping -> `inflation ... (REFUSE) -> (PASS)`,
rc=1.

Limit: both machines, both networks, one operator. That is not an outsider run.
