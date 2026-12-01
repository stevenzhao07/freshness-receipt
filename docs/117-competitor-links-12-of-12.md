# 117 — Twelve competitor citations, twelve machine checks

Every competitor claim in `123` is backed by a URL that we re-fetched, not remembered.

The first checker was wrong: it searched PDF endpoints for HTML markers (always a miss) and
treated a sidebar `sign in` link as a paywall. It reported 5/12. It was rebuilt to check
`content-type` and byte size for PDFs, to read markers on the HTML `/abs/` page, and to treat
only 401/403, login redirects and `Just a moment` as walls. Result: 11/12 reachable from this
machine, plus `docs.gaia-x.eu` confirmed from a second machine (this one times out on it).

"Reachable" proves the address still serves that document. It does not prove the quoted
sentence is correct; that still needs the per-claim check in `118`.
