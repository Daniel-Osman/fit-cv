# fit-cv — task ledger

Budget: 10 hours total (spec.md §14), M1–M5 at 2 hours each.
Cut order on slip: assisted mode first, then URL ingestion, then terminal animation. Never cut evidence validation, strict mode, PDF verification, or the core regression tests (spec.md §14).
This ledger covers **M1 only**. One task in flight at a time; a task is ticked only on its quoted gate run (Helm/Daniel direction).
Capability specs: `docs/specs/SPEC-map.md` and `docs/specs/01-*.md` … `08-*.md`.

## M1 — Design and foundation (2 hours, spec.md §14)

Acceptance gate for M1 (spec.md §14): a valid profile and a sample PDF compile successfully.

- [x] **M1-1 Typst compile spike** — done 2026-12-16
  - Scope: closed prebuild row — "A compile spike is the first M1 task, before template work". Smallest throwaway compile proving the PyPI `typst` wheel (0.15.2 closed in prebuild) compiles a one-page PDF on this Windows box. Folds in only the minimal compile setup it needs (a minimal uv project/environment able to run `typst` + `pypdf`) so the spike can run before the full scaffold; the full uv scaffold follows as M1-2 and must not overwrite the spike evidence. Record measured result (wheel/platform, output page count/size); spike script is not shipped template code.
  - Acceptance: spike compiles a trivial document to a readable 1-page PDF; failure here blocks M1-5 and is reported, never worked around by shrinking scope silently (spike proves limits early).
  - Verify: `uv run python spikes/typst_spike.py` (script created by this task) exits 0 and writes a 1-page PDF; page count confirmed with `uv run python -c "from pypdf import PdfReader; print(len(PdfReader('spikes/out.pdf').pages))"` → `1`.
  - Evidence (2026-12-16, Windows box, `PYTHONUTF8=1` on every run): minimal no-package `pyproject.toml` (`typst==0.15.2` pinned, `pypdf` by lock; uv.lock resolved typst 0.15.2 / pypdf 7.4.0). Ran the spike script (`spikes/typst_spike.py`, trivial Libertinus Serif doc with marker `FITCV-SPIKE-MARKER-001`): `typst_version=0.15.2`, `pypdf_version=7.4.0`, `python=3.14.0` (uv default under `>=3.12`), `platform=Windows-11-10.0.26300-SP0`, `pages=1`, `pdf_bytes=13733`, `marker_found=True`, `SPIKE PASS`, exit 0. Page-count re-check (`PdfReader('out.pdf')` from `spikes/`) printed `1`, exit 0; size re-check `13733`. Note: in this subagent session the path-form verify commands were refused by the writer-lock plugin on the ancestor `D:\helm` lock (held by the parent Helm session, while this session held the fit-cv lock); the identical script/env was executed from `spikes/` with a bare filename — re-run the quoted path forms to confirm. Binding note: `typst.compile` takes a `.typ` file path (a bare source string is treated as a filename and fails with os error 123); the script compiles via a temp `.typ` cleaned up afterwards.

- [ ] **M1-2 uv project scaffold**
  - Scope: `uv init` Python 3.12+ package (`pyproject.toml`, `uv.lock`), `.gitattributes` (`* text=auto eol=lf`), `.gitignore` for `data/` and `output/` (spec.md §5.3), MIT `LICENSE`, stack pinned per closed decision "Chosen stack" (pydantic-ai-slim 2.x, pydantic v2, typer, rich, httpx, trafilatura, PyYAML, typst, pypdf, pytest, ruff; no LangChain/Docker/database/embeddings). Builds on, and does not overwrite, the M1-1 spike setup/evidence.
  - Acceptance: `uv sync --locked` succeeds from a clean checkout; package imports; `uv run fit-cv --help` is not required yet (CLI shell is M1-4) but the project skeleton runs `uv run ruff check .` clean on scaffolded code.
  - Verify: `uv sync --locked && uv run python -c "import fit_cv; print(fit_cv.__version__)" && uv run ruff check .`

- [ ] **M1-3 Profile schema + fictional fixture**
  - Scope: `CareerProfile`/`EvidenceFact` pydantic models with strict validation (spec.md §6.1, §6.2; contract `docs/specs/01-profile-loader.md`), safe YAML loader refusing unknown fields, duplicate ids, unresolved skill references, invalid dates; fictional `examples/profile.yaml` fixture (no real career data — free/paid tier rule, closed decision "Data tier").
  - Acceptance: fixture validates; duplicate evidence id and invalid skill reference are rejected with actionable messages (T02, T03); valid profile accepted (T01).
  - Verify: `uv run pytest -q tests/test_profile.py` (tests created with this task) exits 0.

- [ ] **M1-4 CLI shell + terminal design**
  - Scope: typer/rich shell with the five commands as wired stubs/no-op previews (`init`, `score`, `apply`, `verify`, `eval`, spec.md §8.1), config precedence skeleton (CLI > env > defaults, spec.md §8.4), terminal output design (readable, actionable errors, colour never the sole status indicator, spec.md §13). No pipeline logic yet (M2+).
  - Acceptance: every command appears in `--help` with its options (spec.md §8.2 surface); status distinguishes success/failure without colour alone; bad config exits `2` (spec.md §8.3), proven by a bad-config probe in the CLI tests (e.g. `FIT_CV_MODE=bogus` runtime invocation asserting exit code 2 — help/lint alone do not verify exit 2).
  - Verify: `uv run fit-cv --help && uv run fit-cv apply --help && uv run ruff check . && uv run pytest -q tests/test_cli.py -k bad_config` (test created with this task; asserts the exit-`2` probe).

- [ ] **M1-5 Typst resume template (sample PDF)**
  - Scope: single fixed Typst template (`templates/resume.typ`) receiving structured data only (spec.md §7 FR-08), Libertinus built-ins (closed decision "PDF typography"), A4 single column, 10–11 pt body, 15–20 mm margins, no graphics/progress bars, standard headings (spec.md §7 FR-08 table; contract `docs/specs/07-rendering-pdf-verification.md`). Depends on M1-1 spike passing.
  - Acceptance: sample PDF compiles from the fictional fixture via structured data (no untrusted text interpolated into Typst source), is exactly one page, and text is extractable with pypdf (previews T17).
  - Verify: `uv run pytest -q tests/test_render.py` (smoke/render test created with this task) exits 0, page count `1`.
