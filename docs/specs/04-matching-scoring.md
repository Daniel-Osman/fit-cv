# 04 — Matching + scoring

Status: capability contract derived from spec.md v1.0 (frozen). No code yet.
Owns: FR-04. Tests: T07, T08.
Later module/test area: `src/fit_cv/matching.py`, `src/fit_cv/models.py`; `tests/test_matching.py` (spec.md §5.3).

## Inputs / outputs

- Inputs: a validated `CareerProfile` (spec.md §6.2, from `01-profile-loader.md`) and a validated `JobSpec` whose requirements passed the source-quote gate (spec.md §6.3, from `03-job-extraction.md`).
- Outputs: per-requirement `RequirementMatch` values (`requirement_id`, `status`, `evidence_ids`, `reason`, spec.md §6.2) collected into `FitScore` (`score`, `coverage`, `matches`, `mandatory_gaps`, spec.md §6.2), plus the evidence ranking used for selection downstream (M2 acceptance, spec.md §14).
- This stage is fully deterministic and offline: matching, scoring, verification, formatting and reporting must not require an LLM (spec.md §9.1); profile validation, verification, rendering and mocked evaluations work offline (spec.md §13).

## Normative rules

- Matching uses normalized skill names, approved aliases, evidence tags, profile metadata and exact or explicitly mapped requirement matches (spec.md §7 FR-04). Aliases live in the profile (closed decision "Matching strategy") — the matcher invents no synonyms of its own.
- No embeddings or semantic vector search in the MVP (spec.md §7 FR-04; out-of-scope table spec.md §2; closed decisions "Chosen stack", "Matching strategy").
- Each requirement receives exactly one of four statuses (spec.md §7 FR-04):
  - `matched` — supported by career evidence, 100% contribution.
  - `partial` — partially supported, 50% contribution.
  - `unknown` — insufficient evidence, 0% contribution.
  - `unmet` — the profile explicitly contradicts the requirement, 0% contribution.
- Unknown qualifications must not be presented as confirmed deficiencies (spec.md §7 FR-04). `unknown` and `unmet` are reported distinctly; only `unmet` asserts a contradiction.
- The score is documented requirement coverage. It must never automatically reject a job below a threshold, and must never be described as the probability of receiving an interview (spec.md §7 FR-04; closed decision "Matching strategy").
- Categories absent from a job description are excluded and their weights proportionally redistributed; if no requirements can be evaluated, the score is unavailable rather than zero (spec.md §7 FR-04). "Unavailable" is a distinct outcome from a 0 score.
- Mandatory qualifications are reported separately from the numerical score (spec.md §7 FR-04): `FitScore.mandatory_gaps` (spec.md §6.2) carries them, and a low/high number never buries a mandatory gap (T08).
- Every match carries `evidence_ids` and a `reason` (spec.md §6.2): the fit report is explainable, requirement by requirement (spec.md §3 workflow step 3, §7 FR-10 `fit-report.md`). A `matched`/`partial` status without evidence ids is invalid input to later stages (E001/E012 enforced in `05-strict-assembly-verification.md`).

## Failure / exit behaviour

- No evaluable requirements (§7 FR-04): the score is unavailable. This is not an application error (spec.md §8.3 last line applies to low scores generally; a fortiori an unavailable score is reported, not crashed on).
- A low score is never an exit-code error (spec.md §8.3: "A low job-fit score is not an application error"). `fit-cv score` on a poor match still exits `0` (spec.md §8.1, §8.3).
- Invalid inputs reaching this stage (unvalidated requirement, unresolved evidence id) are validation failures, not scoring outcomes: exit `5` when evidence validation fails (spec.md §8.3), enforced jointly with `05-strict-assembly-verification.md`.

## Invariant guards

- Deterministic enforcement: the same profile + `JobSpec` always yields the same matches, score and ranking (spec.md §1.3 "Deterministic enforcement", §13 "Reproducibility"). No randomness, no model calls, no time-of-day inputs.
- The matching engine never invents qualifications (spec.md §5.2 prohibited behaviour). Absence of evidence yields `unknown`, never a fabricated match.
- Score wording guard: reports say coverage, never interview probability or auto-rejection (spec.md §7 FR-04).
- Evidence ids on matches are the only bridge to claims downstream; fabricated ids fail E001 downstream (T11).

## Test mapping

- T07 known job requirements produce the correct deterministic score (spec.md §12.2) — hand-computable fixtures, offline.
- T08 missing mandatory qualification reported separately (spec.md §12.2) — appears in `mandatory_gaps`, not hidden inside the number.

## Open points (interim behaviour until Daniel answers in `docs/gate/decisions.md`)

Two questions are genuinely unresolved by the frozen text and are appended there as `open` rows (2026-12-16). The interim rules below keep this contract implementable without pretending the questions are settled:

- **Partial-match criteria** (open): spec.md §7 FR-04 freezes the `partial` label and its 50% contribution but not what earns it. Interim: `partial` requires some deterministic support short of a full skill match — e.g. evidence-tag or profile-metadata overlap without an exact/alias skill match — and always carries the supporting `evidence_ids` and a `reason` naming the weaker support. Exact/alias skill evidence is `matched`; no support is `unknown`; explicit contradiction (`unmet`) requires positive profile evidence against the requirement, not mere absence. The precise tag/metadata threshold is Daniel's to set.
- **Example weights normative?** (open): spec.md §7 FR-04 presents 40/25/20/10/5 (required technical skills / responsibilities / experience and seniority / preferred qualifications / domain familiarity) under the heading "Interactive example of the proposed scoring algorithm", so the frozen text does not state them normatively. Interim: treat 40/25/20/10/5 as the proposed starting weights — they may be implemented, but must live in one named constant/table so a different Daniel-approved weighting replaces numbers, not logic. The frozen redistribution and unavailable-score rules above apply under any weighting.
