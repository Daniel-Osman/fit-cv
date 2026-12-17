# NOW - fit-cv

Index: incubator/fit-cv. Gate passed; public docs-only repo pushed. Spec pass 2026-12-16. M1 closed PASS (round 2); M2 closed PASS 2026-12-17; SPEC-map approved by Daniel 2026-12-17; Q-01..Q-04 closed (0 open rows).

## Status

Gate ran in `shipwright/research/fit-cv/` on 2026-12-03 (`PASS`); tree moved same day into `docs/product/`, `docs/gate/`, `docs/design/`. Gate is path-based, does not re-run here. Public MIT docs-only repo; no code/profile/key at filing.

Spec pass 2026-12-16: `docs/specs/SPEC-map.md` + specs 01–08 derived from frozen spec; M1 ledger in `tasks/todo.md`; Q-01..Q-04 rows appended, all closed 2026-12-17 (M2–M5 ledger approved same day, autonomous slice-to-slice).

M1 closed PASS (round 2): Typst spike (typst 0.15.2 / pypdf 7.4.0, verified 1-page PDF); uv src-layout scaffold on CPython 3.13; strict profile models + YAML loader + fictional fixture; CLI shell (5 commands) + §8.4 config resolver (exit 2); Typst resume template (structured JSON only). Evidence in `tasks/todo.md`; close record `M-M1` in `HISTORY.md`.

M2 closed PASS 2026-12-17: ingestion (file/stdin, HTML via trafilatura, 30k cap, raw-byte SHA-256; URL M2-1b cut-second, unbuilt/conditional); JobSpec models + source-quote gate; extraction adapter (verbatim §9.2, sanitized AiError/BudgetError, count-only budget); matching/scoring/ranking (Q-01/Q-02 normative; round-2/2b token-sequence containment — SQL≠NoSQL, C≠C++/C#, Node≠Node.js, NET≠.NET); score CLI (exits 0/2/3/4/7, reproducible report). Evidence + round-2/2b addenda in `tasks/todo.md`.

M3-1..M3-4 done 2026-12-17: `TailoredClaim`/`TailoredCV`/`AuditResult` (frozen §6.2) + `assemble_strict` (fact-exact text, `modified=false`, summary `""` per Q-03); `verify_cv` enforcing E001–E012; `llm.rewrite_claims` (verbatim §9.3, shared request budget, selected-evidence-only payloads) + `pipeline.assemble_assisted` (validate → one corrective → warned strict fallback; approver seam, never auto-approved); `pipeline.run_pipeline_strict` (§10 order, `PipelineAuditError` carries `.audit`, nothing returned on failed audit). Per-slice RED/GREEN + both ruff gates quoted in `tasks/todo.md`.

M3 round-2..2k E004 hardening (2026-12-17; through round-2l committed by Helm, M3 closed PASS `M-M3`; per-round mechanisms, GREEN counts, hashes and probes in `tasks/todo.md` M3-2 addenda): r2 invented-capitalized-employer detection → r2b lowercase preposition-context (+Daniel waiver) → r2c employment-verb context (+waive) → r2d unified ≤4-token employer span (+waive) → r2e full-sentence span (+waive #4) → r2f universal whitelist scan (+waive #5) → r2g de-skip led/managed (+waive #6) → r2h empty CLAIM_VERBS (+waive #7) → r2i pure subsequence containment (+waive #8) → r2j token identity-or-reject (+waive #9, `never`-deletion holdout) → r2k raw verbatim (+waive #10, sign-flip holdout): modified claims must raw-equal their evidence facts (`claim.strip() == " ".join(fact.strip())`, ends-strip only), closing `+30%` vs `-30%` → r2l exactly-one-ID (+waive #11, two-fact concatenation holdout): modified claims must cite exactly one evidence id and raw-equal that single fact (multi-fact join removed; direct verify locks only — two-ID claim unconstructible through the assisted adapter); GREEN 159/159 both files, full 324/324, both ruff gates exit 0. M4-1 done: audited `TailoredCV` renders via profile identity/headers + claims grouped by parent; Q-04 overflow drops lowest-ranked project claims (audit warnings + outcome tuple), core-only overflow raises `RenderOverflowError`; GREEN 11/11 render, full 329/329, ruff clean. M4-2 done: FR-09 verification (extraction/pages/headings/contact/metrics/claims vs audited CV, dropped claims excluded) gates publish-after-verify — failures raise `PdfVerificationError`, prior artifact untouched; GREEN 23/23 render, full 341/341, ruff clean. M4-3 done (uncommitted, awaiting Helm commit + M4 milestone review): `apply` end-to-end (strict default, assisted via terminal approver default-No, labelled structurally validated + human-reviewed) publishing exactly six FR-10 artifacts to `<output>/<slug>-<hash8>/` via staging; `RunReport` in run.json (stage-count usage, flat 0.004/0.009 cost estimates, pre-request max-cost guard); full spec-08 exit map 0–7; `verify <run-dir>` recomputes profile/artifact/run-id hashes + FR-09; GREEN targeted 92/92, full 357/357, both ruff gates exit 0. M4 round-2 fix (reviewer round-1 FAIL, confirmation pending): `verify_run_dir` manifest keys must equal the exact four-digest set `apply` writes (removed digest previously vacuously passed); GREEN full 363/363, both ruff gates exit 0.

Decisions closed, not to be reopened: frozen `spec.md` stack (no embeddings), 10-hour target with §14 cut order, Google Gemini via pydantic-ai, strict mode as the guarantee, MIT public repo now / PyPI later, Stitch set as post-MVP portfolio page.

## Next

Helm commits M4-3 fix, then M4 round-2 confirmation (same reviewer, Helm-routed; no review spawned here). M5 only after M4 PASS. M2-1b URL-ingestion schedule call remains conditional/unrecorded; does not block M4.

## Verified

- 2026-12-03: gate `PASS` in research tree; layout re-checked after move; public GitHub repo created and filed tree pushed.
- 2026-12-16: spec pass (SPEC-map + 8 specs, FR-01..10/E001..012/T01..20/M1..M5); M1-1 Typst spike PASS (1-page PDF, 13,733 bytes).
- 2026-12-17: M1-2..M1-5 PASS (scaffold, loader, CLI shell, template); M1 closed PASS round 2 (`M-M1` in `HISTORY.md`).
- 2026-12-17: M2 closed PASS (incl. round-2/2b boundary fixes under Daniel cap waiver); M3-1..M3-4 implemented, suites + both ruff gates quoted per slice in `tasks/todo.md`.
- 2026-12-17: M3 closed PASS (`M-M3` record, `0e6c58c`); M4-1+M4-2 render/verify GREEN (23/23 targeted, 341/341 full); M4-3 apply/verify/artifacts GREEN (92/92 targeted, 357/357 full, both ruff gates exit 0; probes: 6 artifacts + hash recompute, verify 0→5 on profile edit, budget exit 7 at 0 seam calls, provider exit 4); unsettled: M4 milestone review via Helm.
