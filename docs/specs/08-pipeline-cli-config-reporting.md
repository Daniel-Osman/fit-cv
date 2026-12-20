# 08 — Pipeline / CLI / config / reporting / artifacts

Status: capability contract derived from spec.md v1.0 (frozen). No code yet.
Owns: FR-10. Tests: T15, T20.
Later module/test area: `src/fit_cv/pipeline.py`, `src/fit_cv/cli.py`, `src/fit_cv/config.py`, `src/fit_cv/report.py`, `src/fit_cv/models.py`; `tests/test_pipeline.py`, `tests/conftest.py` (fake model); `.github/workflows/ci.yml` (M5, spec.md §5.3, §14).

## Inputs / outputs

- Inputs: profile path, job source, and options resolved by config precedence (below). Entry points: `fit-cv init|score|apply|verify|eval` (spec.md §8.1).
- Outputs per successful run (spec.md §7 FR-10): an isolated output directory `<output>/<job-slug>-<hash>/` containing `resume.pdf`, `resume.json`, `fit-report.md`, `audit.json`, `run.json`, `job.json`. Artifacts include profile and job hashes where relevant (spec.md §7 FR-10). `score` writes no PDF (spec.md §8.1); `--dry-run` previews generation without publishing artifacts (spec.md §8.2).
- `RunReport` fields: `run_id`, `status`, `model`, `duration`, `usage`, `estimated_cost` (spec.md §6.2). `job.json` carries the normalized requirements (`JobSpec`, spec.md §6.2); `resume.json` the structured resume + evidence references; `audit.json` the `AuditResult` (spec.md §6.2, §7 FR-10 table).

## Normative rules — pipeline

- Sequential pipeline in a modular monolith; probabilistic AI separated from deterministic logic (spec.md §5.1, §5.2 component table: CLI does input/output only, Pipeline sequences execution with no unbounded retries, AI adapter does extraction/rewriting only, Renderer/Reporting have their prohibitions).
- Stage order is the frozen contract (spec.md §10): load/validate profile → ingest job → extract requirements → validate requirements (`03-job-extraction.md` gate) → calculate fit → select evidence → assemble strict resume → (assisted only: rewrite → validate rewrites → human approval → apply approved) → final audit → render to temporary PDF → (verify + publish, `07-rendering-pdf-verification.md`). Production code adds bounded retries, usage accounting, timeouts, dry-run behaviour and failure cleanup (spec.md §10 note).
- Execution lifecycle: any failed stage terminates safely unless an explicitly defined fallback exists (spec.md §10) — the only strict fallback is FR-06 assisted-rewrite **validation** failure after one corrective request (`06-...md`); extraction failure has no strict fallback (`03-...md`), and the remaining defined paths are rewrite decline (`06-...md`) and the ingestion pasted-text hint (`02-...md`).
- Component prohibitions (spec.md §5.2): the reporting engine never records credentials; the pipeline never retries unboundedly; the CLI carries no business logic.

## Normative rules — CLI + config

- Commands (spec.md §8.1): `fit-cv init` (workspace/profile), `fit-cv score <source>` (fit only, no PDF), `fit-cv apply <source>` (generate + verify), `fit-cv verify <run-dir>` (revalidate previous output), `fit-cv eval` (evaluation suite; `--live` against a real model, spec.md §8.2).
- Options (spec.md §8.2): `--mode assisted`, `--dry-run`, `--profile <path>`, `--model <provider:model>`, `--max-cost <usd>`, `--output <dir>`, plus `eval --live`.
- Config keys (spec.md §8.4): `FIT_CV_MODEL`, `FIT_CV_PROFILE`, `FIT_CV_OUTPUT`, `FIT_CV_MODE` (default `strict`), `FIT_CV_MAX_REQUESTS` (3), `FIT_CV_MAX_RETRIES` (1), `FIT_CV_TIMEOUT_SECONDS` (30), `FIT_CV_MAX_COST_USD` (0.05).
- Precedence (spec.md §8.4): CLI arguments over environment variables over application defaults. Centralized configuration (spec.md §13).
- Execution limits (spec.md §9.4): typical strict 1 request, assisted 2, maximum 3 per run; 1 corrective retry; 30,000-character cleaned-text cap; 30s default timeout; no model tools. Automatic framework retries count toward the same limits; usage tracked centrally through the AI adapter (spec.md §9.4).
- Cost limiting: conservative estimates before additional requests (spec.md §8.2). Price table (closed decision "Cost estimate and price table" / prebuild "Model prices"): `gemini-3.5-flash-lite` 0.30 in / 2.50 out per 1M tokens; `gemini-3.8-flash` 0.75/3.75 to 2026-12-31, then 1.50/7.50. Estimates: 0.004 per strict run, 0.009 per assisted run (closed decision). The cost limit is an estimate guard, not an absolute billing guarantee (spec.md §8.2).

## Normative rules — reporting + artifacts

- Measure and record latency, token consumption, estimated cost and validation results per run (spec.md §1.3 "Measurable quality", §12.4 metrics). Structured local JSON reports (spec.md §13 "Observability").
- Failed runs must not publish a resume as a successful result; temporary rendering files are cleaned up (spec.md §7 FR-10). No successful-PDF publication gate lives here as twin to `07-rendering-pdf-verification.md` T19.
- `fit-cv verify <run-dir>` revalidates previous output (spec.md §8.1) against the stored hashes (profile/job hashes, spec.md §7 FR-10) — a profile edited since the run is detected, not silently re-endorsed.
- `fit-cv eval` runs the offline suite by default (fake model, no secrets in CI — closed decisions "Test and eval depth", prebuild "CI runners": GitHub Actions ubuntu-latest + windows-latest) and the five live fixtures with `--live` (spec.md §12.3, §8.2). Live numbers must come from live runs, never fabricated (spec.md §12.5).

## Failure / exit behaviour (spec.md §8.3 — this spec owns the table)

| Code | Meaning | Owning stage |
| --- | --- | --- |
| 0 | Successful execution | — |
| 1 | Unexpected application error | any unhandled failure |
| 2 | Invalid input or configuration | profile/config/CLI (`01-...md`) |
| 3 | Ingestion failure | `02-ingestion.md` |
| 4 | AI provider or response failure | `03-...md`, `06-...md`, T15 |
| 5 | Evidence validation failure | `05-...md` |
| 6 | PDF rendering or verification failure | `07-...md` |
| 7 | Budget exceeded | request/cost limits, T20 |

- A low job-fit score is not an application error (spec.md §8.3).
- Budget exhaustion (requests, retries, or estimated cost) terminates safely with exit `7` (spec.md §8.3, T20): no further model calls, no partial publication.
- Exit-code precedence (implementation choice — spec.md §8.3 freezes the meanings, not their precedence, applied consistently in `03-...md`, `06-...md` and here): the budget guard is checked before any additional request, so budget exhaustion at that point is exit `7`; provider timeout or invalid-response retry exhaustion within budget is exit `4`.
- Every early-failure path cleans up: temp renders removed, no dangling run directory marked successful, terminal output states ATS readiness language only where applicable (spec.md §7 FR-09).

## Invariant guards

- Secret handling: provider credentials come from environment variables only (spec.md §8.4, §11 "API key leakage" — environment variables and redacted logs; `GEMINI_API_KEY` named, never valued, in config/logs/repo). Reporting records model/usage/cost, never credentials (spec.md §5.2).
- Privacy: git-ignored profiles and output directories (spec.md §11); minimized model payloads — provider receives only necessary evidence, identity/contact excluded (spec.md §11); local-first, no database/server/auth/web app (spec.md §1.3, §2). Hard tier guard (closed decision "Data tier"; prebuild "Model tier"): real profiles/evidence run only on the paid tier; the free tier is fictional-fixtures-only — no real career data to a free-tier endpoint, ever. This is a hard guard on every provider payload (extraction and rewriting alike), not a default.
- Path safety: sanitized filenames and controlled output paths (spec.md §11 "Path traversal"); run-directory slugs derive from title + hash, never raw untrusted text.
- Offline core: profile validation, verification, rendering and mocked evaluations work offline; live extraction/rewriting need the provider (spec.md §13). Declining network must not corrupt local state.
- Reproducibility: committed lockfile and versioned prompts (spec.md §13); `uv.lock` committed (closed decision "Python runtime").

## Test mapping

- T15 invalid model response gives bounded fallback or failure (spec.md §12.2), split by stage: (a) extraction — the FR-06-permitted corrective retry is OPTIONAL here ("may attempt", spec.md §7 FR-06); an unusable/unrepaired extraction response exits `4`, no strict fallback, no matching on unverified requirements (`03-...md`); (b) assisted rewrite validation failure — exactly one corrective request (chosen behaviour under FR-06's permission), then strict fallback with warning (spec.md §7 FR-06); (c) provider failure on the rewrite request itself — exit `4`, no strict fallback (`06-...md`). Via `tests/test_pipeline.py` with a fake/injectable model.
- T20 execution budget exhausted terminates safely (spec.md §12.2) — exit `7`, no further requests, no published success.
- T19 twin: publication gate (above). FR-10 acceptance: isolated run directory with all six artifacts and hashes (spec.md §7 FR-10).
- M5 (spec.md §14): regression suite, five live cases (spec.md §12.3), GitHub Actions on ubuntu-latest + windows-latest with the offline fake-model suite (closed decisions "Test and eval depth", prebuild "CI runners").

## Open points

None owned here. The four open rows (partial criteria, weights, strict summary, overflow ranking) constrain `04-...md`, `05-...md` and `07-...md`; this spec only guarantees their outputs flow through unchanged.
