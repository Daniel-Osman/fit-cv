# NOW - fit-cv

Index: incubator/fit-cv. Gate passed; public docs-only repo pushed. Spec pass 2026-12-16. M1 closed PASS (round 2); M2 closed PASS 2026-12-17; SPEC-map approved by Daniel 2026-12-17; Q-01..Q-04 closed (0 open rows).

## Status

Gate ran in `shipwright/research/fit-cv/` on 2026-12-03 (`PASS`; decisions/prebuild all closed, critique `Verdict: sound`); tree moved same day into `docs/product/`, `docs/gate/`, `docs/design/`. Gate is path-based, does not re-run here. Public MIT docs-only repo; no code/profile/key at filing.

Spec pass 2026-12-16: `docs/specs/SPEC-map.md` + specs 01–08 derived from frozen spec; M1 ledger in `tasks/todo.md`; Q-01..Q-04 rows appended, all closed 2026-12-17 (M2–M5 ledger approved same day, autonomous slice-to-slice).

M1 closed PASS (round 2): Typst spike (typst 0.15.2 / pypdf 7.4.0, verified 1-page PDF); uv src-layout scaffold on CPython 3.13; strict profile models + YAML loader + fictional fixture; CLI shell (5 commands) + §8.4 config resolver (exit 2); Typst resume template (structured JSON only, sample PDF 1 page). Evidence in `tasks/todo.md`; close record `M-M1` in `HISTORY.md`.

M2 closed PASS 2026-12-17: ingestion (file/stdin, HTML via trafilatura, 30k cap, raw-byte SHA-256; URL M2-1b cut-second, unbuilt/conditional); JobSpec models + source-quote gate; extraction adapter (verbatim §9.2, sanitized AiError/BudgetError, count-only budget); matching/scoring/ranking (Q-01/Q-02 normative; round-2/2b token-sequence containment — SQL≠NoSQL, C≠C++/C#, Node≠Node.js, NET≠.NET); score CLI (exits 0/2/3/4/7, reproducible report). Evidence + round-2/2b addenda in `tasks/todo.md`.

M3-1..M3-4 done 2026-12-17: `TailoredClaim`/`TailoredCV`/`AuditResult` (frozen §6.2) + `assemble_strict` (fact-exact text, `modified=false`, summary `""` per Q-03); `verify_cv` enforcing E001–E012; `llm.rewrite_claims` (verbatim §9.3, shared request budget, selected-evidence-only payloads) + `pipeline.assemble_assisted` (validate → one corrective → warned strict fallback; approver seam, never auto-approved); `pipeline.run_pipeline_strict` (§10 order, `PipelineAuditError` carries `.audit`, nothing returned on failed audit). Per-slice RED/GREEN + both ruff gates quoted in `tasks/todo.md`.

M3 round-2 revision done 2026-12-17 (uncommitted, final round): E004 invented-proper-noun detection in `verify.py` — Sol holdout found an invented employer ("Juniper Observatory") passed verification and reached the approver; now E004 → corrective/fallback with approver untouched. Locked tests appended RED first (`test_verify.py` + `test_pipeline.py` re-signed), then GREEN 100/100 both files (full suite 265/265); both ruff gates exit 0; holdout probe reproduced on fixed tree. Evidence addendum in `tasks/todo.md` (M3-2). Round-2b (Daniel "Fix + waive cap", uncommitted): case-independent E004 — lowercase `at novalume` now E004 via preposition-context + sentence-pair rules (narrowed pair rule recorded in todo; `Developed SQL` positive preserved); GREEN 112/112 both files (full 277/277), probes quoted in todo round-2b addendum. Round-2c (Daniel "Fix + waive again", uncommitted): employment-verb E004 context {joined, joining} (article-skip, generic-head exemption recorded in todo) closes the `Joined vellumworks…` holdout; GREEN 121/121 both files (full 286/286), probes quoted in todo round-2c addendum. Round-2d (Daniel "Structural span rule + waive", uncommitted): ONE unified employer-context span (≤4 tokens; skip set incl. triggers/{i, that}; boundary + numeric-stop recorded in todo) replaces the preposition-only + verb+exemption loops, closing the `Joined the firm sablemesh…` holdout; GREEN 128/128 both files (full 293/293), probes quoted in todo round-2d addendum. Round-2e (Daniel "Full-sentence span + waive" #4, uncommitted): span now runs trigger→sentence-end (no bound, numeric skip-continue, duration-unit skip, content-gated conjunctions recorded in todo), closing the `at 3 lanternworks` holdout + 5th-token/post-boundary residuals; GREEN 134/134 both files (full 299/299), probes quoted in todo round-2e addendum. Round-2f (Daniel "Universal token scan + waive" #5 with B+C+D approved, uncommitted): span loop superseded by all-sentence universal whitelist scan (exact closed skip sets incl. CLAIM_VERBS in todo; round-2d pins converted to rejection locks, `data` fixture word removed), closing the second-sentence `brackenforge` holdout; GREEN 138/138 both files (full 303/303), probes quoted in todo round-2f addendum. Round-2g (Daniel "De-skip responsibility verbs + waive" #6, uncommitted): CLAIM_VERBS loses {led, managed} (final 12 quoted in todo; fact-supported role verbs still pass via whitelist), closing the `Managed the team…` holdout; GREEN 143/143 both files (full 308/308), probes quoted in todo round-2g addendum.

Decisions closed, not to be reopened: frozen `spec.md` stack (no embeddings), 10-hour target with §14 cut order, Google Gemini via pydantic-ai, strict mode as the guarantee, MIT public repo now / PyPI later, Stitch set as post-MVP portfolio page.

## Next

M3 milestone re-review, round 2 (final; fresh Sol reviewer) on the frozen tree once Helm commits the round-2 revision. Then M4 per the approved ledger. M2-1b URL-ingestion schedule call remains conditional/unrecorded; does not block M3.

## Verified

- 2026-12-03: gate `PASS` in research tree; layout re-checked after move; public GitHub repo created and filed tree pushed.
- 2026-12-16: spec pass (SPEC-map + 8 specs, FR-01..10/E001..012/T01..20/M1..M5); M1-1 Typst spike PASS (1-page PDF, 13,733 bytes).
- 2026-12-17: M1-2..M1-5 PASS (scaffold, loader, CLI shell, template); M1 closed PASS round 2 (`M-M1` in `HISTORY.md`).
- 2026-12-17: M2 closed PASS (incl. round-2/2b boundary fixes under Daniel cap waiver); M3-1..M3-4 implemented, suites + both ruff gates quoted per slice in `tasks/todo.md`.
- 2026-12-17: M3 round-2 E004 fix GREEN (100/100 targeted, 265/265 full); pending final re-review.
