# Changelog

## 0.1.1 (2026-12-20)

Published 2026-12-20 on PyPI (tag `v0.1.1` -> `cc6b509`, Publish run
`50554442372` attempt 1 SUCCESS; install with `pip install fit-cv==0.1.1`).

### Added

- URL ingestion (M2-1b, commit `982c3c2`): `fit-cv apply|score <URL>`
  fetches job text over HTTP/HTTPS under the closed policy — SSRF
  destination guard (DNS-resolved addresses must all be public;
  loopback/private/link-local refused, re-checked after every redirect),
  at most 5 redirects, 10 second timeout, 5 MB streamed response cap,
  and a pasted-text fallback message on every URL failure. Hashing,
  strict UTF-8 decoding, HTML cleaning and the 30,000-character cap
  match the file/stdin paths.

## 0.1.0 (2026-12-19)

First release candidate of fit-cv, an evidence-grounded, local-first resume
compiler. Shipped scope, by milestone (records `M-M1`..`M-M5` in
`HISTORY.md`):

- M1 — design and foundation: strict profile models and safe YAML loader
  (fictional fixture), five-command CLI shell with config precedence and
  exit-2 bad-config handling, Typst resume template fed only by structured
  data, and a verified one-page sample PDF.
- M2 — core matching engine: file/stdin ingestion (Markdown passthrough,
  HTML to text, 30k cap, raw-byte hash provenance), `JobSpec` models with a
  source-quote gate, the Gemini extraction adapter (structured output,
  sanitized errors, request-count budget guard), deterministic matching,
  scoring and evidence ranking, and the `score` CLI producing a reproducible
  documented-coverage report (exits 0/2/3/4/7).
- M3 — tailoring and guardrails: `TailoredCV` models, strict assembly that
  rebuilds claim text from source facts (no generated career claims), the
  E001–E012 verification engine, and the assisted rewrite pipeline
  (validate, one corrective pass, warned strict fallback; human approver,
  never auto-approved).
- M4 — end-to-end pipeline: rendering of audited CVs (one page, overflow
  drops lowest-ranked project claims), FR-09 PDF verification gating
  publish-after-verify, `apply` publishing exactly six run artifacts with a
  `RunReport` usage/budget record and the full 0–7 exit map, and `verify`
  recomputing hashes over a run directory.
- M5 — testing and release: offline `eval` over the five frozen fixtures
  with per-case expected coverage and adversarial checks, gated `--live`
  mode, both-OS CI on a frozen lockfile, and README plus a reproducible
  terminal demo written from frozen facts only.

Post-M5 live evidence (2026-12-17): the first complete live outcome set for
all five eval cases — 4 PASS, with `partial_match` FAIL as observed
(live coverage 0.500 vs the offline-fake-derived expected 0.333; the live
phrasing triggers the Q-01 tag-overlap partial by design, and the expected
value was not adjusted).

Published to PyPI on 2026-12-19 (tag `v0.1.0`, trusted publishing via
GitHub Actions run 50540470532 attempt 3): install with `pip install fit-cv`.
