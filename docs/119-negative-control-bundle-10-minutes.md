# 119 — The ten-minute bundle

The corpus is designed so that a stranger with Python and no credentials can reach a verdict
in about ten minutes:

```
git clone https://github.com/stevenzhao07/freshness-receipt
cd freshness-receipt
python3 tools/verify_all.py
```

No network, no token, no install. `verify_all.py` hashes every file against `SHA256SUMS`
(tolerant of CRLF), runs the reference decider in `--reference` mode, the registry checks,
the composition invariant, the translation controls and the decision policy, then grades
whatever verdicts you supply with `--verdicts`.

A harness that can only say PASS is worthless. This one has its own negative controls: delete
`reference/RULESET.json` and it reports 11 reason deltas and exit code 1.
