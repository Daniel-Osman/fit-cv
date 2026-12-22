# fit-cv — task ledger

Budget: 10 hours total (spec.md §14), M1–M5 at 2 hours each.
Cut order on slip: assisted mode first, then URL ingestion, then terminal animation. Never cut evidence validation, strict mode, PDF verification, or the core regression tests (spec.md §14).
This ledger covers **M1 (complete) + M2–M5**. One task in flight at a time; a task is ticked only on its quoted gate run (Helm/Daniel direction). M2 tasks are ledgered in order below; M2-1b (URL ingestion) is conditional and runs only if the cut order/budget keeps it after M2-4. M3–M5 ledgers appended 2026-12-17 are awaiting Daniel's approval of the full M2–M5 plan; on approval they run autonomously slice-to-slice (locked tests → build → full slice gate incl. `ruff format --check` → commit by Helm) with no per-slice go.
Capability specs: `docs/specs/SPEC-map.md` and `docs/specs/01-*.md` … `08-*.md`.

Closed state (2026-12-23): no open tasks. The preamble above is the original pre-build framing; where it speaks in future tense (M2-1b conditional, M2-M5 awaiting approval), the closed records below govern - M2-1b was built 2026-12-20 and M2-M5 ran on Daniel's 2026-12-17 approval. Full Scope/Acceptance/Verify/Evidence prose for every closed entry was moved verbatim to `HISTORY/` in the 2026-12-23 ledger weight migration (index: `HISTORY.md`); each one-line record below points at its record. Review-round addenda (M2-4 round-2/2b, M3-2 round-2 to round-2l, M4-3 round-2, front-door round-2) are filed with their parent slice - see the `HISTORY.md` index.

## M1 — Design and foundation (2 hours, spec.md §14)

Acceptance gate for M1 (spec.md §14): a valid profile and a sample PDF compile successfully.

- [x] **M1-1 Typst compile spike** — closed 2026-12-16 (f6e7807) — record: HISTORY/m1.md
- [x] **M1-2 uv project scaffold** — closed 2026-12-17 (dc43592) — record: HISTORY/m1.md
- [x] **M1-3 Profile schema + fictional fixture** — closed 2026-12-17 (7b1c384) — record: HISTORY/m1.md
- [x] **M1-4 CLI shell + terminal design** — closed 2026-12-17 (a3e2bc1) — record: HISTORY/m1.md
- [x] **M1-5 Typst resume template (sample PDF)** — closed 2026-12-17 (6089094) — record: HISTORY/m1.md

## M2 — Core matching engine (2 hours, spec.md §14)

Acceptance gate for M2 (spec.md §14): Job description produces a reproducible fit report.

Budget note: 2-hour target per spec.md §14; actuals are measured per slice in each task's evidence (as in M1) — the gate is the reproducible report, not the clock. Q-01/Q-02 are closed (adopted by Daniel 2026-12-17) and normative below; Q-03/Q-04 are closed (adopted by Daniel 2026-12-17: omit the strict summary; adopted overflow ranking) and are non-goals in M2. No mechanism choice in this section is a Daniel decision — no open decisions remain, and neither Q-03 nor Q-04 gates M2.

- [x] **M2-1 Ingestion (file/stdin core)** — closed 2026-12-17 (79cd0e5) — record: HISTORY/m2.md
- [x] **M2-1b URL ingestion** — closed 2026-12-20 (982c3c2) — record: HISTORY/m2.md
- [x] **M2-2 JobSpec models + source-quote gate** — closed 2026-12-17 (488a8d5) — record: HISTORY/m2.md
- [x] **M2-3 Extraction adapter** — closed 2026-12-17 (33d6cb2) — record: HISTORY/m2.md
- [x] **M2-4 Matching + scoring + evidence ranking** — closed 2026-12-17 (e1b765e) — record: HISTORY/m2.md
- [x] **M2-5 Score CLI + reproducible fit report** — closed 2026-12-17 (e5e9db1) — record: HISTORY/m2.md

## M3 — Tailoring and guardrails (2 hours, spec.md §14)

Acceptance gate for M3 (spec.md §14): Unsupported claims cannot pass the defined validation gate.

Budget note: 2-hour target per spec.md §14; actuals measured per slice in each task's evidence. Q-03 (strict summary construct vs omit) is closed 2026-12-17: strict assembly omits the summary entirely (spec `05-strict-assembly-verification.md`). Assisted mode (M3-3) is cut-first on slip (spec.md §14) and nothing strict depends on it.

- [x] **M3-1 TailoredCV models + strict assembly** — closed 2026-12-17 (18d1e35) — record: HISTORY/m3-a.md
- [x] **M3-2 Verification engine** — closed 2026-12-17 (c99417a) — record: HISTORY/m3-a.md + HISTORY/m3-b.md
- [x] **M3-3 Assisted rewriting + approval** — closed 2026-12-17 (186c7b7) — record: HISTORY/m3-b.md
- [x] **M3-4 Pipeline strict path (internal)** — closed 2026-12-17 (84c837f) — record: HISTORY/m3-b.md

## M4 — End-to-end pipeline (2 hours, spec.md §14)

Acceptance gate for M4 (spec.md §14): A real job description produces a verified resume and audit.

Budget note: 2-hour target per spec.md §14; actuals measured per slice. Q-04 (section-selection/overflow ranking) is closed 2026-12-17: ranking reuses the M2 evidence ranking (spec `07-rendering-pdf-verification.md`).

- [x] **M4-1 Render audited TailoredCV** — closed 2026-12-17 (05b6531) — record: HISTORY/m4.md
- [x] **M4-2 PDF verification (FR-09)** — closed 2026-12-17 (67ad446) — record: HISTORY/m4.md
- [x] **M4-3 apply CLI connection + run artifacts + runtime/usage reporting** — closed 2026-12-17 (27e25b7) — record: HISTORY/m4.md

## M5 — Testing and release (2 hours, spec.md §14)

Acceptance gate for M5 (spec.md §14): CI passes and independent review finds no release blockers.

Budget note: 2-hour target per spec.md §14; actuals measured per slice. Q-03/Q-04 are closed 2026-12-17 (adopted omit-summary and overflow-ranking rules govern M3/M4). The publish step (PyPI/release) stays Daniel-gated and is a non-goal here.

- [x] **M5-1 Eval surface** — closed 2026-12-17 (73a1324) — record: HISTORY/m5.md
- [x] **M5-2 GitHub Actions CI** — closed 2026-12-17 (a4b468e) — record: HISTORY/m5.md
- [x] **M5-3 README + terminal demo** — closed 2026-12-17 (a80f6f9) — record: HISTORY/m5.md
- [x] **M5-4 Milestone-close evidence** — closed 2026-12-17 (0346b0c) — record: HISTORY/m5.md

## Post-M5 - release, publish and front door (closed)

- [x] **Post-M5 follow-up note** — closed 2026-12-17 (dc4419a) — record: HISTORY/post-m5.md
- [x] **Live-eval diagnostic + rerun evidence** — closed 2026-12-17 (7f41516) — record: HISTORY/post-m5.md
- [x] **Partial-match live explanation** — closed 2026-12-17 (0f29bb9) — record: HISTORY/post-m5.md
- [x] **Dependency audit + push/CI evidence** — closed 2026-12-17 (c909c13) — record: HISTORY/post-m5.md
- [x] **RC R0 close-out hygiene** — closed 2026-12-19 (e2c08a6) — record: HISTORY/post-m5.md
- [x] **RC R1 packaging hygiene** — closed 2026-12-19 (cc12647) — record: HISTORY/post-m5.md
- [x] **RC R2 build + clean-install proof - STOPPED** — closed 2026-12-19 — record: HISTORY/post-m5.md
- [x] **RC R2-fix bundled eval fixtures** — closed 2026-12-19 (28546f2) — record: HISTORY/post-m5.md
- [x] **RC R3 release notes + frozen Full gate** — closed 2026-12-19 (2f2b07e) — record: HISTORY/post-m5.md
- [x] **RC record typed (M-RC record)** — closed 2026-12-19 (8f106ac) — record: HISTORY/post-m5.md
- [x] **Publish prep** — closed 2026-12-19 (47685d4) — record: HISTORY/post-m5.md
- [x] **Publish attempt blocked on pending publisher** — closed 2026-12-19 (d7ba09a) — record: HISTORY/post-m5.md
- [x] **Published to PyPI 0.1.0** — closed 2026-12-19 (ab9113d) — record: HISTORY/post-m5.md
- [x] **Release docs** — closed 2026-12-20 (d11a6e5) — record: HISTORY/post-m5.md
- [x] **0.1.1 release prep** — closed 2026-12-20 (cc6b509) — record: HISTORY/post-m5.md
- [x] **0.1.1 published to PyPI** — closed 2026-12-20 (71242af) — record: HISTORY/post-m5.md
- [x] **Portfolio front door** — closed 2026-12-20 (1e6c032) — record: HISTORY/post-m5.md
- [x] **GitHub Pages live** — closed 2026-12-20 (b284339) — record: HISTORY/front-door.md
- [x] **Front door fidelity pass** — closed 2026-12-20 (442b2b7) — record: HISTORY/front-door.md
- [x] **Front door composition rebuild (incl. round-2 addendum)** — closed 2026-12-20 (0a82f1b) — record: HISTORY/front-door.md
- [x] **Demo re-placement** — closed 2026-12-20 (4256796) — record: HISTORY/front-door.md
- [x] **Demo click-to-play facade** — closed 2026-12-20 (c90b204) — record: HISTORY/front-door.md
- [x] **Posterless click-to-play** — closed 2026-12-20 (c21432f) — record: HISTORY/front-door.md
- [x] **Designer critique pass** — closed 2026-12-20 (6aa54a5) — record: HISTORY/front-door.md
- [x] **Watch pop-up modal** — closed 2026-12-20 (9861551) — record: HISTORY/front-door.md
- [x] **Spacing pass (superseded, never committed)** — closed 2026-12-20 — record: HISTORY/front-door.md
- [x] **Stitch rebuild** — closed 2026-12-20 (8ee0aa3) — record: HISTORY/front-door.md
- [x] **Undo + Commands preview tidy** — closed 2026-12-20 (8dcbec5) — record: HISTORY/front-door.md
- [x] **GIF demo removed, recorded-session terminal preview** — closed 2026-12-20 (317b32f) — record: HISTORY/front-door.md
- [x] **Play-once typewriter playback** — closed 2026-12-20 (5f00c10) — record: HISTORY/front-door.md
- [x] **Horizontal shake fix** — closed 2026-12-20 (c1b956d) — record: HISTORY/front-door.md
- [x] **Legible code chips + thin transparent scrollbars + playback reliability** — closed 2026-12-20 (c1b956d) — record: HISTORY/front-door.md
- [x] **Escalation wording fixes** — closed 2026-12-20 (0acd13a) — record: HISTORY/front-door.md
- [x] **Public-repo cleanup** — closed 2026-12-20 (d37ed0d) — record: HISTORY/front-door.md
