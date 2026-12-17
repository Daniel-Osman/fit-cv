M-M2 — PASS (2026-12-17) — Core matching engine
Acceptance: Job description produces a reproducible fit report (frozen spec §14); `fit-cv score` end-to-end reruns produced byte-identical report content.
Intent: `docs/product/intent.md` - non-goals checked
Plan round: approved full M2–M5 ledger; M2 slices M2-1..M2-5 in `tasks/todo.md`
Changed: M2 implementation and evidence across `src/fit_cv/{ingest.py,llm.py,matching.py,cli.py,models.py}`, M2 locked tests, and ledger/evidence · Index: c328380664540bc864d4e2ed2f218b8a0f3735c2 · nothing staged
Gates: `git diff --check` → 0; `git diff --cached --check` → 0; `git diff --check e3782ee..HEAD` → 0; `$env:PYTHONPATH=(Resolve-Path src).Path; uv run --no-sync python -m pytest -q` → 0 (`164 passed`); `uv run --no-sync ruff check .` → 0; `uv run --no-sync ruff format --check .` → 0 (`39 files already formatted`).
Behavior: M2-1 ingestion; M2-2 JobSpec models + quote gate; M2-3 extraction adapter; M2-4 deterministic matching/scoring/ranking; M2-5 score CLI and reproducible report. Q-01..Q-04 closed.
Negative: Reviewer NoSQL/SQL and C/C++ false-match probes reproduced and fixed; round-2 token-boundary fix and round-2b token-sequence fix. Extraction budget counts requests only (cost cap unenforced until M4); private output type; adapter-owned single corrective retry. Residuals: M2-1b URL conditional undecided; cosmetic DC-M1 T15/T17 label; Python 3.13.18 vs documented 3.13.14; pip-audit unavailable offline.
Holdout: `uv run --no-sync python -` with copy-local `PYTHONPATH`, quote-verified mandatory CI-CD against CI-only evidence → `status="unknown"`, `evidence_ids=[]`, `mandatory_gaps=["req_cicd"]`, `score=0.0`, exit 0.
Review: Sol reviewer — round 1 FAIL (substring match); round 2 FAIL (`+` delimiter caused C/C++ false match); round-2b token-sequence fix `c05319c` — confirmation PASS under Daniel's 2-round-cap waiver.
Spend: M2 executed inside the approved autonomous M2–M5 run; per-slice actuals and evidence in tasks/todo.md (M2-1..M2-5 ticks).
Open: M2-1b URL ingestion conditional, undecided (cut-second); NOW.md 8,434 bytes over 7 KB budget; DC-M1 cosmetic T15/T17 label; .python-version 3.13.18 vs documented 3.13.14; pip-audit unavailable offline; shared-junction review-copy stale-import quirk (copy-local PYTHONPATH route used).

M-M1 — PASS (2026-12-17) — Design and foundation
Acceptance: valid profile + sample PDF compile successfully (frozen spec §14).
Intent: `docs/product/intent.md` - non-goals checked
Plan round: no plan gate - M1 slices derive from frozen spec §14 (M1) and the M0 spec pass; ledger in tasks/todo.md (M1-1..M1-5)
Changed: `.gitattributes`, `.gitignore`, `.python-version`, `NOW.md`, `examples/profile.yaml`, `pyproject.toml`, `spikes/typst_spike.py`, `src/fit_cv/{__init__.py,cli.py,config.py,models.py,profile.py,render.py}`, `src/fit_cv/templates/resume.typ`, `tasks/todo.md`, `tests/{test_cli.py,test_profile.py,test_render.py}`, `uv.lock` · Index: bae39e2aec616dfae020669f1df11f9d642e5a9d · nothing staged
Gates: `git diff --check` → 0; `git diff --check --cached` → 0; `git diff --check 6608276..HEAD` → 0; `uv sync --locked` → 0; `uv run pytest -q -o cache_dir=review-venv/pytest-cache` → 0 (28 passed); `uv run ruff check .` → 0; `uv run ruff format --check .` → 0 (32 files already formatted); `uv run fit-cv --help` → 0; `uv run fit-cv apply --help` → 0; `uv run python spikes/typst_spike.py` → 0
Behavior: `tests/test_profile.py`, `tests/test_cli.py`, `tests/test_render.py` - 28 cases - profile validation, CLI config/error behavior and PDF rendering
Negative: round-1 milestone reviewer FAIL proved the defects red (ruff format --check exit 1 on 7 files; ruff check I001 import-sort at tests/test_render.py:11 in the review copy) — format-only revision 8d350ad, round-2 reviewer re-run green on both gates; locked suites cover hostile strings, bad config exit 2, duplicate fact ids
Holdout: Rendered the fictional profile with two certifications, one omitting issuer and year → exit 0, `pages=1; CERTIFICATIONS Windward Safety Certificate — Aster Training (2025) Harbor First Aid`; `render_ms=187.1`
Review: shipwright-reviewer session ses_d7bfce3bbffewK6sahC6xT9NN1 (GPT-6.2 Sol) — round 1: FAIL, 2 frozen-gate findings, functional acceptance passed; round 2: PASS, 0 blocking, residuals (SPEC-map corrective wording, exit 7-vs-4 wording, 3.13.18 pin) carried to M2 prep as FOLLOW-UP
Spend: shipwright-reviewer (GPT-6.2 Sol) — milestone review rounds 1-2; no external product API spend in M1 (no Gemini calls; all local)
Open: SPEC-map corrective-wording fix; exit 7 vs 4 wording distinction; `.python-version` pin `3.13` resolving to 3.13.18 vs documented dev-box 3.13.14 (no failure resulted). Four open decision rows remain: partial-match criteria; FR-04 weights normative?; strict-summary construction vs omission; section-selection/overflow ranking — none blocks M1; first two gate M2 scoring.

M0 — PASS (2026-12-16) — Step 1 spec pass
Acceptance: Step 1 of the approved outline — `docs/specs/SPEC-map.md` plus one capability spec per capability derived from frozen `spec.md`, open points appended to `docs/gate/decisions.md`, M1 ledger in `tasks/todo.md`, docs only, frozen source untouched.
Intent: `docs/product/intent.md` - non-goals checked (single-user local-first CLI; no server, accounts, database, or web surface added)
Plan round: no plan gate - slice derives specs from the frozen spec already passed at the 2026-12-03 pre-build gate; docs only, no code
Changed: `docs/specs/SPEC-map.md`, `docs/specs/01-profile-loader.md` … `08-pipeline-cli-config-reporting.md`, `tasks/todo.md`, `docs/gate/decisions.md`, `README.md`, `NOW.md` · Index: `778d72ce61d7db2dfa4f65401d44eca486a20b7f` · nothing staged (`git diff --cached --stat` empty)
Gates: `git diff --check` and frozen-path diff exited `0`; the untracked-doc trailing-whitespace scan found no matches. No runnable suite exists in this slice.
Behavior: n/a - documentation only; coverage counts (10 FR / 12 E / 20 T present in capability files and map, zero missing) prove traceability, not runtime behavior
Negative: round-1 reviewer greps proved the defects red (`rg 'paid|free.tier' docs/specs` no matches; T15 strict-fallback grep outside assisted validation; spike-not-first grep in `tasks/todo.md`/`NOW.md`) — FAIL round 1, fixed, PASS round 2
Holdout: none possible — documentation only; no runnable surface.
Review: shipwright-reviewer session `ses_d7f32b36affeE80j34K7sTdYN4` — round 1: 3 blocking findings; round 2: 0 blocking, 2 residual follow-ups — classified actionable (fixed) | residual (align "may" corrective wording and exit 7-vs-4 wording before M3)
Spend: shipwright-reviewer (GPT-6.2 Sol) — 2 requests — round 1 FAIL, round 2 PASS
Open: 4 `open` decision rows awaiting Daniel (partial-match criteria; FR-04 example weights normative?; strict-summary construction vs omission; section-selection/overflow ranking) — none blocks M1; spec-pass diff uncommitted pending Daniel's commit say-so; runtime behavior UNVERIFIED (no code yet)
