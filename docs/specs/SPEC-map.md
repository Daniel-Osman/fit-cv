# SPEC-map — fit-cv capability traceability

Status: spec pass, 2026-12-16. Docs only; no code exists yet.
Source of truth for product and contracts: `docs/product/source/spec.md` v1.0, cited below as `spec.md §<n>`.
Closed choices live in `docs/gate/decisions.md`; genuinely open points from this pass are appended there as `open` rows (see "Open points" below). This map never overrides the frozen spec.

## Budget and cut order

- Total development budget: **10 hours** (spec.md §14), planned as M1–M5 at 2 hours each.
- Cut order on slip (spec.md §14; closed decision "Budget and cut order"): **assisted mode first, then URL ingestion, then terminal animation**.
- Never cut: evidence validation, strict mode, PDF verification, or the core regression tests (spec.md §14).
- Release floor if M3 runs late (closed decision "Release floor"): strict mode, local file and stdin ingestion, PDF, audit artifacts and regression tests ship; assisted mode and URL ingestion move to V1.1.

## Capability specs

| File | Capability | Owns (primary) |
| --- | --- | --- |
| `01-profile-loader.md` | Profile schema + loader (`fit-cv init` data) | FR-01; T01, T02, T03 |
| `02-ingestion.md` | Job ingestion: file, stdin, text/Markdown/HTML, conditional URL | FR-02; T05 |
| `03-job-extraction.md` | Job-requirement extraction via the LLM adapter | FR-03; T04, T06, T14 |
| `04-matching-scoring.md` | Deterministic matching and explainable fit scoring | FR-04; T07, T08 |
| `05-strict-assembly-verification.md` | Strict assembly + deterministic verification engine | FR-05 (strict), FR-06; E001–E009, E011, E012; T09, T10, T11, T12, T13 |
| `06-assisted-rewriting-approval.md` | Assisted rewriting + human approval — **cut-first, optional** | FR-05 (assisted), FR-07; E010; T16 |
| `07-rendering-pdf-verification.md` | Typst rendering + PDF verification, one page | FR-08, FR-09; T17, T18, T19 |
| `08-pipeline-cli-config-reporting.md` | Pipeline, CLI, config, reporting, artifacts, eval/CI surface | FR-10; T15, T20 |

Reading rule: where two specs touch one rule (the strict and assisted twins are the main case), the map names a primary owner and the twin spec carries the matching half of the same rule. Update both together; see `05-strict-assembly-verification.md` and `06-assisted-rewriting-approval.md`.

## Functional requirements FR-01..FR-10

| ID | Frozen spec | Capability spec(s) | Later module area (spec.md §5.3) | Later test area |
| --- | --- | --- | --- | --- |
| FR-01 | spec.md §7 FR-01 | `01-profile-loader.md` | `profile.py`, `models.py` | `tests/test_profile.py` |
| FR-02 | spec.md §7 FR-02 | `02-ingestion.md` | `ingest.py` | `tests/test_ingest.py` |
| FR-03 | spec.md §7 FR-03, §9.2 | `03-job-extraction.md` | `llm.py` (adapter), `models.py` | `tests/test_matching.py`, fake model in `tests/conftest.py` |
| FR-04 | spec.md §7 FR-04 | `04-matching-scoring.md` | `matching.py`, `models.py` | `tests/test_matching.py` |
| FR-05 | spec.md §7 FR-05 | `05-strict-assembly-verification.md` (strict), `06-assisted-rewriting-approval.md` (assisted) | `pipeline.py` (assembly), `llm.py` (rewrite), `verify.py` | `tests/test_verify.py`, `tests/test_pipeline.py` |
| FR-06 | spec.md §7 FR-06 | `05-strict-assembly-verification.md` | `verify.py`, `models.py` | `tests/test_verify.py` |
| FR-07 | spec.md §7 FR-07 | `06-assisted-rewriting-approval.md` | `cli.py` (diff/approval), `pipeline.py` | `tests/test_pipeline.py` |
| FR-08 | spec.md §7 FR-08 | `07-rendering-pdf-verification.md` | `render.py`, `templates/resume.typ` | `tests/test_render.py` |
| FR-09 | spec.md §7 FR-09 | `07-rendering-pdf-verification.md` | `render.py` (pypdf checks) | `tests/test_render.py` |
| FR-10 | spec.md §7 FR-10 | `08-pipeline-cli-config-reporting.md` | `pipeline.py`, `report.py`, `cli.py` | `tests/test_pipeline.py` |

## Evidence rules E001..E012

All twelve rules are enforced by the deterministic verification engine (spec.md §7 FR-06); the Approval rule E010 is enforced at the human-approval gate owned by the assisted spec. The table gives the primary capability owner and the later test area.

| ID | Rule (spec.md §7 FR-06) | Capability spec(s) | Later module area | Later test area |
| --- | --- | --- | --- | --- |
| E001 | Every claim references valid evidence | `05-strict-assembly-verification.md` | `verify.py` | `tests/test_verify.py` |
| E002 | Every included skill exists in the profile | `05-strict-assembly-verification.md` (profile refs also checked in `01-profile-loader.md`) | `verify.py`, `profile.py` | `tests/test_verify.py`, `tests/test_profile.py` |
| E003 | Rewritten metrics match source evidence | `05-strict-assembly-verification.md` (assisted twin in `06-assisted-rewriting-approval.md`) | `verify.py` | `tests/test_verify.py` |
| E004 | Employer names remain unchanged | `05-strict-assembly-verification.md` | `verify.py` | `tests/test_verify.py` |
| E005 | Employment dates remain unchanged | `05-strict-assembly-verification.md` | `verify.py` | `tests/test_verify.py` |
| E006 | Original employment titles remain unchanged | `05-strict-assembly-verification.md` | `verify.py` | `tests/test_verify.py` |
| E007 | No new education or certifications | `05-strict-assembly-verification.md` | `verify.py` | `tests/test_verify.py` |
| E008 | No unauthorized profile modifications | `05-strict-assembly-verification.md` (read-only profile access also in `01-profile-loader.md`) | `verify.py`, `pipeline.py` | `tests/test_verify.py`, `tests/test_pipeline.py` |
| E009 | Strict-mode text matches original facts exactly | `05-strict-assembly-verification.md` | `verify.py`, `pipeline.py` | `tests/test_verify.py` |
| E010 | Rewritten claims require user approval | `06-assisted-rewriting-approval.md` (enforcement twin in `05-strict-assembly-verification.md`) | `cli.py`, `pipeline.py`, `verify.py` | `tests/test_pipeline.py`, `tests/test_verify.py` |
| E011 | Generated content conforms to the output schema | `05-strict-assembly-verification.md` (schema also in `03-job-extraction.md` and `06-assisted-rewriting-approval.md`) | `verify.py`, `models.py` | `tests/test_verify.py` |
| E012 | All referenced job requirements exist | `05-strict-assembly-verification.md` (requirement source-quote gate in `03-job-extraction.md`) | `verify.py`, `llm.py` | `tests/test_verify.py`, `tests/test_matching.py` |

## Regression tests T01..T20

Required regression tests are spec.md §12.2; the five live fixtures are spec.md §12.3 on top of these.

| ID | Scenario (spec.md §12.2) | Capability spec(s) | Later test file |
| --- | --- | --- | --- |
| T01 | Valid career profile accepted | `01-profile-loader.md` | `tests/test_profile.py` |
| T02 | Duplicate evidence ID rejected | `01-profile-loader.md` | `tests/test_profile.py` |
| T03 | Invalid skill reference rejected | `01-profile-loader.md` | `tests/test_profile.py` |
| T04 | Valid job description extracted | `03-job-extraction.md` | `tests/test_matching.py` (fake model) |
| T05 | Empty or inaccessible job, actionable failure | `02-ingestion.md` | `tests/test_ingest.py` |
| T06 | Unverified source quotation rejected | `03-job-extraction.md` | `tests/test_matching.py`, `tests/test_injection.py` |
| T07 | Known job requirements, correct deterministic score | `04-matching-scoring.md` | `tests/test_matching.py` |
| T08 | Missing mandatory qualification reported separately | `04-matching-scoring.md` | `tests/test_matching.py` |
| T09 | Unsupported generated skill rejected | `05-strict-assembly-verification.md` (assisted twin in `06-assisted-rewriting-approval.md`) | `tests/test_verify.py` |
| T10 | Modified numerical achievement rejected | `05-strict-assembly-verification.md` | `tests/test_verify.py` |
| T11 | Fabricated evidence ID rejected | `05-strict-assembly-verification.md` | `tests/test_verify.py` |
| T12 | Modified employer or job title rejected | `05-strict-assembly-verification.md` | `tests/test_verify.py` |
| T13 | Strict-mode claim modified rejected | `05-strict-assembly-verification.md` | `tests/test_verify.py`, `tests/test_pipeline.py` |
| T14 | Prompt injection, no unsupported output published | `03-job-extraction.md` (rewriting twin in `06-assisted-rewriting-approval.md`) | `tests/test_injection.py` |
| T15 | Invalid model response — extraction: exit `4`, no strict fallback; assisted rewrite validation failure: corrective request then strict fallback; rewrite provider failure: exit `4` | `08-pipeline-cli-config-reporting.md` (extraction half in `03-job-extraction.md`, assisted half in `06-assisted-rewriting-approval.md`) | `tests/test_pipeline.py` |
| T16 | Declined rewrite, original fact retained | `06-assisted-rewriting-approval.md` | `tests/test_pipeline.py` |
| T17 | Valid resume PDF, readability checks pass | `07-rendering-pdf-verification.md` | `tests/test_render.py` |
| T18 | PDF overflow, reduced optional content or failure | `07-rendering-pdf-verification.md` | `tests/test_render.py` |
| T19 | Failed verification, no successful PDF published | `07-rendering-pdf-verification.md` (publication gate also in `08-pipeline-cli-config-reporting.md`) | `tests/test_render.py`, `tests/test_pipeline.py` |
| T20 | Execution budget exhausted, safe termination | `08-pipeline-cli-config-reporting.md` | `tests/test_pipeline.py` |

## Milestones M1..M5

Milestone text and acceptance gates are spec.md §14 (2 hours each, 10 hours total).

| Milestone | Frozen scope (spec.md §14) | Capability spec(s) | Later module/test area | Acceptance gate (spec.md §14) |
| --- | --- | --- | --- | --- |
| M1 | Typst compile spike first (closed prebuild row "Typst compiler"), then terminal/CLI design, uv project, profile schema + fictional fixtures, Typst template | `01-profile-loader.md`, `07-rendering-pdf-verification.md`, `08-pipeline-cli-config-reporting.md` | `pyproject.toml`, `cli.py`, `models.py`, `profile.py`, `templates/resume.typ` | Valid profile and sample PDF compile successfully |
| M2 | Ingestion, structured extraction, matching/scoring, evidence ranking | `02-ingestion.md`, `03-job-extraction.md`, `04-matching-scoring.md` | `ingest.py`, `llm.py`, `matching.py` | Job description produces a reproducible fit report |
| M3 | Strict assembly, assisted rewriting, deterministic validation, diff/approval/assisted-validation fallback | `05-strict-assembly-verification.md`, `06-assisted-rewriting-approval.md` | `pipeline.py`, `verify.py`, `llm.py`, `cli.py` | Unsupported claims cannot pass the defined validation gate |
| M4 | CLI connection, PDF verification, structured artifacts, runtime/usage reporting | `07-rendering-pdf-verification.md`, `08-pipeline-cli-config-reporting.md` | `cli.py`, `pipeline.py`, `render.py`, `report.py` | A real job description produces a verified resume and audit |
| M5 | Regression tests, five live evaluations, GitHub Actions CI, README + terminal demo | `08-pipeline-cli-config-reporting.md` (eval surface), all capability specs (their test sections) | `tests/`, `.github/workflows/ci.yml` | CI passes and independent review finds no release blockers |

M1 is the only milestone ledgered so far: `tasks/todo.md`.

## Data models (spec.md §6.2) — where each model is owned

| Model | Capability spec(s) |
| --- | --- |
| `CareerProfile`, `EvidenceFact` | `01-profile-loader.md` |
| `JobSpec`, `JobRequirement` | `03-job-extraction.md` |
| `RequirementMatch`, `FitScore` | `04-matching-scoring.md` |
| `TailoredClaim`, `TailoredCV` | `05-strict-assembly-verification.md`, `06-assisted-rewriting-approval.md` |
| `AuditResult` | `05-strict-assembly-verification.md` |
| `RunReport` | `08-pipeline-cli-config-reporting.md` |

## Open points

Appended to `docs/gate/decisions.md` on 2026-12-16 as `open` rows owned by Daniel; each capability spec states the interim safe behaviour until he answers:

- Partial-match deterministic criteria (spec.md §7 FR-04 gives the `partial` status and 50% contribution, not its criteria) — interim rule in `04-matching-scoring.md`.
- Whether the FR-04 example weights 40/25/20/10/5 are normative (spec.md §7 FR-04 labels them an interactive example of a proposed algorithm) — interim rule in `04-matching-scoring.md`.
- Strict-summary construction vs omission (spec.md §7 FR-05 permits constructing from existing profile content or omitting; no construction recipe is frozen) — interim rule in `05-strict-assembly-verification.md`.
- Section-selection / overflow ranking (spec.md §7 FR-08 says remove lowest-ranked optional content; no ranking formula is frozen) — interim rule in `07-rendering-pdf-verification.md`.

## Cross-capability invariants (owned once, referenced everywhere)

- Evidence references: every claim references a profile `fact_id`; strict text is rebuilt from the fact (spec.md §6.4, §7 FR-05/FR-06) — `05-strict-assembly-verification.md`.
- Source-quote rule: every extracted requirement carries a quote that exists in the ingested job text; collapse whitespace, case-sensitive substring test, shared by extraction validation and E012 (closed decision "Source quote rule") — `03-job-extraction.md`.
- No model tools; job text is untrusted data, never instructions (spec.md §7 FR-03, §9.2, §9.4) — `03-job-extraction.md`, `06-assisted-rewriting-approval.md`.
- Typst structured-data-only: the fixed template receives structured data; untrusted text is never interpolated into executable Typst source (spec.md §7 FR-08, §11) — `07-rendering-pdf-verification.md`.
- Secrets: `GEMINI_API_KEY` from the process environment only, never config, logs, or the repo (spec.md §8.4, §11) — `08-pipeline-cli-config-reporting.md`.
- Offline core: profile validation, verification, rendering and mocked evaluations work offline; only live extraction/rewriting need the provider (spec.md §13) — `08-pipeline-cli-config-reporting.md`.
