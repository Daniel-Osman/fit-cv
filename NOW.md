# NOW - fit-cv

Index: incubator/fit-cv. Gate passed; public docs-only repo pushed. Spec pass done 2026-12-16. M1 closed (PASS, round 2); M2 closed PASS 2026-12-17; SPEC-map approved by Daniel 2026-12-17; Q-01..Q-04 closed 2026-12-17 (0 open rows).

## Status

The gate ran in `shipwright/research/fit-cv/` and printed `PASS` on 2026-12-03: seven files present, sixteen rows in `docs/gate/decisions.md` and twelve in `docs/gate/prebuild.md` all `closed`, and `Verdict: sound` as the last line of `docs/gate/critique.md`. The tree moved here the same day and was filed into `docs/product/`, `docs/gate/` and `docs/design/`.

The gate is path-based, so it does not re-run in this tree. The record travels with the build instead.

The repository is public, MIT, docs only. No code, no profile, no key. The first commit is the filed tree.

Spec pass done 2026-12-16 (uncommitted): `docs/specs/SPEC-map.md` plus eight capability specs (`01-*.md` to `08-*.md`) derived from the frozen spec, an M1-only ledger in `tasks/todo.md`, and four `open` rows appended to `docs/gate/decisions.md` (partial-match criteria, whether the FR-04 example weights are normative, strict-summary construction vs omission, section-selection/overflow ranking). Still no code.

M1-1 Typst compile spike measured 2026-12-16 (PASS, uncommitted): minimal no-package uv env (`pyproject.toml` + `uv.lock`, typst 0.15.2 / pypdf 7.4.0) compiles a trivial document to a verified 1-page PDF (13733 bytes) on this Windows box; evidence in `tasks/todo.md`. Still pre-scaffold: no `src/`, no template, no CLI.

M1-2 uv project scaffold done 2026-12-17 (uncommitted): the spike `pyproject.toml` flipped to a src-layout package (`src/fit_cv/__init__.py`, `__version__ 0.1.0`; no console script until M1-4), full closed stack locked on pinned CPython 3.13 (`.python-version`; uv 3.13.18) with typst==0.15.2 / pypdf==7.4.0 preserved exactly. Clean-copy `uv sync --locked` + import proven in a temp copy (deleted after); spike still PASS on 3.13. Evidence in `tasks/todo.md`.

M1-3 profile schema + fictional fixture done 2026-12-17 (uncommitted): strict pydantic models (`src/fit_cv/models.py`) + safe YAML loader (`src/fit_cv/profile.py`, `ProfileError` naming offending ids/fields) + fictional `examples/profile.yaml`. Locked tests (helm/test-engineer, hash in todo) went RED first, then GREEN 15/15; test file unedited.

M1-4 CLI shell done 2026-12-17 (uncommitted): typer/rich stubs for all five commands (`src/fit_cv/cli.py`, console script `fit-cv`) over a validated §8.4 config resolver (`src/fit_cv/config.py`, CLI > env > defaults, bad config exits 2). No pipeline, no writes. Locked black-box tests RED first, then GREEN 7/7 (full suite 22/22); evidence in `tasks/todo.md`.

M1-5 Typst resume template done 2026-12-17 (uncommitted): one fixed template (`src/fit_cv/templates/resume.typ`, A4/Libertinus/10pt, ALL-CAPS headings) receiving structured data only via a JSON file (`json()`), driven by `src/fit_cv/render.py` (`build_resume_data` + `render_resume`, temp-compile-then-publish). Sample PDF from the fictional fixture is exactly one page with extractable text. Locked tests RED first, then GREEN 6/6 (full suite 28/28); evidence in `tasks/todo.md`. All M1 implementation tasks (M1-1..M1-5) are now done.

M2 ledger written 2026-12-17 (uncommitted): `tasks/todo.md` now carries M2-1 ingestion, conditional M2-1b URL ingestion, M2-2 JobSpec models + source-quote gate, M2-3 extraction adapter, M2-4 matching/scoring/evidence ranking, M2-5 score CLI + reproducible fit report — all unticked, one in flight. Next = M2-1 ingestion on Daniel's go.

M3–M5 ledgers written 2026-12-17 (uncommitted, planning only): `tasks/todo.md` now carries the full M2–M5 ledger (M3 tailoring/guardrails, M4 end-to-end pipeline, M5 testing/release) — all unticked, awaiting Daniel's approval of the full plan. Q-03/Q-04 closed 2026-12-17 (0 open rows; adopted omit-summary and overflow-ranking rules). M2-1 tests are locked RED (`Tests: shipwright/incubator/fit-cv/tests/test_ingest.py 52487892e02504003571fdfd019946cbec83c88f`); M2-1 implementation is held until that approval, after which M2–M5 run autonomously slice-to-slice.

M2-1 ingestion done 2026-12-17 (uncommitted): `src/fit_cv/ingest.py` (frozen-dataclass `IngestedJob`, `IngestError`, file/stdin, HTML via trafilatura, 30k truncation, raw-byte SHA-256). Locked tests RED first, then GREEN 14/14 (full suite 42/42); both ruff gates exit 0; evidence in `tasks/todo.md`.

M2-2 JobSpec models + source-quote gate done 2026-12-17 (uncommitted): strict `JobRequirement`/`JobSpec`/`RequirementMatch`/`FitScore` + `quote_in_text`/`validate_source_quotes` appended to `src/fit_cv/models.py` (M1-3 models untouched). Locked tests RED first, then GREEN 54/54 (full suite 96/96); both ruff gates exit 0; evidence in `tasks/todo.md`.

M2-3 extraction adapter done 2026-12-17 (uncommitted): `src/fit_cv/llm.py` (pydantic-ai structured extraction, verbatim §9.2 instructions, one adapter-owned corrective retry, count-only budget, sanitized AiError/BudgetError). Locked tests RED first, then GREEN (72/72 M2-2+M2-3+T14, full suite 114/114); both ruff gates exit 0; evidence in `tasks/todo.md`.

M2-4 matching/scoring/ranking done 2026-12-17 (uncommitted): `src/fit_cv/matching.py` (deterministic Q-01/Q-02 semantics, one weights table) + approved one-line `FitScore.coverage: float | None` reconciliation in `models.py`. Locked tests RED first, then GREEN 91/91 in `test_matching.py` (full suite 135/135); both ruff gates exit 0; evidence in `tasks/todo.md`.

M2-5 score CLI done 2026-12-17 (uncommitted): `fit-cv score` wired in `cli.py` (profile → ingest → extract → match → reproducible report; exits 0/2/3/4/7). Locked tests RED first (`test_score.py` new + `test_cli.py` re-signed, one help pin), then GREEN 18/18 both files (full suite 146/146); both ruff gates exit 0; two-run probe byte-identical; evidence in `tasks/todo.md`. M2 implementation complete pending milestone review.

M2 milestone round-2 revision done 2026-12-17 (uncommitted): reviewer FAIL fix — token-boundary phrase containment (one `_contains_phrase` helper for both the skill/alias and fact-tag twins) so "SQL" no longer matches inside "NoSQL" (spec.md:410). Locked tests RED first (3 boundary negatives), then GREEN 99/99 in `test_matching.py` (full suite 154/154); both ruff gates exit 0; reviewer probe reproduced (unknown + mandatory gap + score 0.0); evidence addendum in `tasks/todo.md`.

M2 round-2b revision done 2026-12-17 (uncommitted, Daniel "Fix + waive cap"): Sol holdout found round-2's lookaround helper treated `+` as a delimiter (`C` matched mandatory `C++`). Fix: token-sequence containment in `_contains_phrase` (`c++`/`c#`/`node.js`/`.net` are single tokens; both twins; spec.md:410). Locked tests RED first (5 negatives), then GREEN 109/109 in `test_matching.py` (full suite 164/164); both ruff gates exit 0; own probes quoted (NoSQL unregressed, C-vs-C++ unknown+gap, C++ matched); evidence addendum in `tasks/todo.md`.

M3-1 TailoredCV models + strict assembly done 2026-12-17 (uncommitted): strict `TailoredClaim`/`TailoredCV`/`AuditResult` appended to `models.py` (frozen §6.2:315–317) + `pipeline.assemble_strict` (matched/partial evidence only, rank order, fact-exact text, `modified=false`, summary omitted per Q-03). Locked tests RED first (`test_verify.py` new), then GREEN 49/49 (full suite 213/213); both ruff gates exit 0; evidence in `tasks/todo.md`.

M3-2 verification engine done 2026-12-17 (uncommitted): `verify.verify_cv` enforces E001–E012 deterministically (mutation matrix: T09/E002, T10/E003, T11/E001, T12/E006+E004, T13/E009, plus E005/E007/E010/E011/E012); never raises, never mutates. Locked tests RED first (21 appended), then GREEN 70/70 in `test_verify.py` (full suite 234/234); both ruff gates exit 0; evidence in `tasks/todo.md`.

M3-3 assisted rewriting + approval done 2026-12-17 (uncommitted): `llm.rewrite_claims` (verbatim §9.3 instructions, shared request budget, sanitized errors, selected-evidence-only payloads) + `pipeline.assemble_assisted` (validate → one corrective → warned strict fallback; approver seam, never auto-approved; accepted output labelled `assisted-reviewed`). Locked tests RED first (`test_pipeline.py` new + injection twin appended), then GREEN 18/18 both files (trio 88/88, full suite 250/250); both ruff gates exit 0; call counts locked (provider 1, corrective 2, budget-blocked 1); evidence in `tasks/todo.md`.

M3-4 strict pipeline done 2026-12-17 (uncommitted): `pipeline.run_pipeline_strict` orchestrates ingest → extract → match → strict assemble → verify (§10 order) returning an audited `(TailoredCV, AuditResult)`; typed errors propagate (IngestError/AiError/BudgetError), failed final audit raises `PipelineAuditError` carrying `.audit` with nothing returned. Locked tests RED first (8 appended), then GREEN 23/23 in `test_pipeline.py` (full suite 258/258); both ruff gates exit 0; evidence in `tasks/todo.md`. M3 implementation complete pending milestone review.

Decisions closed, not to be reopened: the `spec.md` stack with no embeddings, a 10-hour target with the cut order in `spec.md` 14, Google Gemini through pydantic-ai, strict mode as the guarantee, MIT with the public repo now and PyPI later, and the Stitch set as the post-MVP portfolio page.

## Next

M3 milestone review (M3-1..M3-4 done; fresh-context reviewer on the frozen tree, both ruff gates + full suite quoted in `tasks/todo.md`).

## Verified

- 2026-12-03: gate `PASS` in the research tree, before the move.
- 2026-12-03: layout re-checked after the move; source tree removed, no file left behind.
- 2026-12-03: public GitHub repository created and the filed tree pushed.
- 2026-12-16: spec pass — `docs/specs/SPEC-map.md` + 8 capability specs covering FR-01..FR-10, E001..E012, T01..T20, M1..M5; M1 ledger in `tasks/todo.md`; 4 open rows appended to `docs/gate/decisions.md`. Docs only, still no code; frozen-tree diff empty.
- 2026-12-16: M1-1 Typst spike PASS — typst 0.15.2 (win_amd64 wheel) compiles a 1-page PDF (13733 bytes, marker verified via pypdf 7.4.0) on Windows-11 (uv Python 3.14.0); minimal no-package uv env only, still pre-scaffold.
- 2026-12-17: M1-2 scaffold PASS — `uv sync --locked` (62-package lock) + import `0.1.0` on CPython 3.13.18, clean-temp-copy sync proven, `ruff check .` clean, spike regression PASS on 3.13 (13733 bytes). No console script until M1-4.
- 2026-12-17: M1-3 profile loader PASS — locked tests RED (15 failed, missing API) then GREEN `15 passed` (`uv run pytest -q tests/test_profile.py`); `ruff check .` clean; locked test hash re-verified unchanged.
- 2026-12-17: M1-4 CLI shell PASS — locked tests RED (7 failed, missing `fit_cv.cli`) then GREEN `7 passed` CLI + full suite `22 passed`; manual `FIT_CV_MODE=bogus` probe exits 2; `ruff check .` clean; locked test hash re-verified unchanged.
- 2026-12-17: M1-5 Typst template PASS — locked tests RED (missing `fit_cv.render`) then GREEN `6 passed` render + full suite `28 passed`; sample PDF `pages=1`, 24316 bytes, text extractable; failed-compile probe leaves prior PDF untouched; `ruff check .` clean; locked test hash re-verified unchanged.
- 2026-12-17: M1 closed (PASS, round 2) — reviewer acceptance gate met: valid profile and sample PDF compiled successfully; evidence in `M-M1` in `HISTORY.md`.
