# 05 — Strict assembly + deterministic verification

Status: capability contract derived from spec.md v1.0 (frozen). No code yet.
Owns: FR-05 (strict half), FR-06. Rules: E001, E002, E003, E004, E005, E006, E007, E008, E009, E011, E012 (E010 owned by `06-assisted-rewriting-approval.md` with its enforcement twin here). Tests: T09, T10, T11, T12, T13.
Later module/test area: `src/fit_cv/pipeline.py` (assembly, spec.md §10), `src/fit_cv/verify.py`, `src/fit_cv/models.py`; `tests/test_verify.py`, `tests/test_pipeline.py` (spec.md §5.3).

## Inputs / outputs

- Inputs: validated `CareerProfile` (spec.md §6.2), `FitScore` with evidence ranking (from `04-matching-scoring.md`), and — for the assisted twin — proposed rewrites from `06-assisted-rewriting-approval.md`.
- Outputs: a `TailoredCV` (`title`, `summary`, `selected_claims`, `skill_ids`, `selected_sections`, spec.md §6.2) whose every selected claim is a `TailoredClaim` (`text`, `evidence_ids`, `modified`, spec.md §6.2); and an `AuditResult` (`passed`, `violations`, `warnings`, `evidence_coverage`, `review_status`, spec.md §6.2) recording the verification outcome for `audit.json` (spec.md §7 FR-10).
- Strict mode is the default (spec.md §7 FR-05; CLI default `fit-cv apply job.txt`, spec.md §8.2). It uses one typical LLM request overall (extraction, spec.md §9.4) and no generated career claims (spec.md §7 FR-05).

## Normative rules — strict assembly

- Original approved wording only: select and reorder facts, deterministic assembly, no generated career claims (spec.md §7 FR-05 strict mode).
- Strict mode must reconstruct claim text directly from the source fact rather than trusting model-generated text (spec.md §6.4). `TailoredClaim.text` in strict mode is the fact's own `text`; `modified` is `false`.
- Strict mode uses an approved professional title and constructs its summary from existing profile content or omits the summary; it must never generate new free-text career claims (spec.md §7 FR-05). See Open points for the interim choice.
- Only user can modify the authoritative profile (spec.md §6.1); assembly reads facts, never writes them (E008).

## Normative rules — deterministic verification (FR-06)

The verification engine enforces (spec.md §7 FR-06):

| Rule | Enforcement in this contract |
| --- | --- |
| E001 | Every claim's `evidence_ids` are non-empty and resolve to profile facts |
| E002 | Every included `skill_ids` entry exists in the profile |
| E003 | Rewritten metrics match source evidence (assisted twin; strict claims are unmodified by construction) |
| E004 | Employer names unchanged from the profile |
| E005 | Employment dates unchanged from the profile |
| E006 | Original employment titles unchanged from the profile |
| E007 | No education/certification entries beyond the profile's |
| E008 | No unauthorized profile modification (spec.md §7 FR-06); byte-identity of inputs after verification is one regression assertion of this rule, not its definition |
| E009 | Strict claim text equals the source fact text exactly |
| E010 | Rewritten claims require approval — twin gate in `06-assisted-rewriting-approval.md` |
| E011 | Generated content conforms to the output schema (strict `pydantic` models, spec.md §6.2) |
| E012 | Referenced `requirement_id`s exist in the validated `JobSpec`; extraction quotes use the source-quote rule (collapse whitespace, case-sensitive substring; closed decision "Source quote rule") |

- When assisted rewrite validation fails, the application makes exactly one corrective generation request, then falls back to strict mode with a clear warning if correction fails (chosen behaviour under FR-06's permission: spec.md §7 FR-06 permits one corrective request — "may attempt" — and this contract always takes it on assisted-validation failure). Strict fallback exists only for this assisted-validation failure — never for extraction (`03-job-extraction.md`) or a provider failure (`06-...md`). Retries are bounded: 1 corrective retry, counted in the same limits (spec.md §9.4).
- Limitation, stated in every assisted-facing surface: deterministic checks cannot fully establish semantic equivalence; assisted output is labelled structurally validated and human-reviewed, never guaranteed factually accurate (spec.md §7 FR-06; closed decision "Semantic checking"). Strict mode carries the guarantee (spec.md §7 FR-05/FR-06).

## Failure / exit behaviour

- Final audit not passed: the pipeline raises and terminates safely (spec.md §10 `raise ValidationError(final_audit)`); exit `5` (evidence validation failure, spec.md §8.3). No successful PDF is published (T19 owned with `07-rendering-pdf-verification.md`).
- Corrective path exhausted on assisted output: fall back to strict assembly with a clear warning (spec.md §7 FR-06) — a degraded success, not a silent one; the warning lands in `AuditResult.warnings` and the run report.
- Any E-rule violation on a strict claim is a hard failure with no correction loop: strict text is rebuilt from facts, so a mismatch means a bug or tampered input, refused (T13, exit `5`).

## Invariant guards

- Strict rebuild-from-fact (spec.md §6.4): strict text is rebuilt from the fact; E009 compares character-for-character against the fact.
- Evidence references only (spec.md §1.3, §6.4): a claim without a resolvable `fact_id` cannot exist after this stage (E001/T11), and a generated skill with no profile skill fails E002/T09.
- Source profile corruption is prohibited behaviour for every component (spec.md §5.2, §11): verification modifies nothing.
- Offline: verification is deterministic code with no LLM dependency (spec.md §9.1, §13).

## Test mapping

- T09 unsupported generated skill rejected (E002, spec.md §12.2).
- T10 modified numerical achievement rejected (E003 on the assisted twin, spec.md §12.2).
- T11 fabricated evidence ID rejected (E001, spec.md §12.2).
- T12 modified employer or job title rejected (E004/E006, spec.md §12.2).
- T13 strict-mode claim modified rejected (E009, spec.md §12.2).
- E005, E007, E008, E011, E012 are covered by the same `tests/test_verify.py` matrix (one mutation per rule, red-before-green).

## Open points (interim behaviour until Daniel answers in `docs/gate/decisions.md`)

- **Strict-summary construction vs omission** (open): spec.md §7 FR-05 permits either constructing the summary from existing profile content or omitting it, and freezes only the prohibition on new free-text claims. No construction recipe is frozen. Interim (safe under both readings): **omit the strict summary** (`TailoredCV.summary` empty) until Daniel answers; construction, if chosen, may only join existing profile strings (approved title, skill names, fact-derived tags) deterministically — never model prose (spec.md §6.2 requires the field; empty satisfies the "omit" branch).
