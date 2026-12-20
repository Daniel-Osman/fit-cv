# 01 — Profile schema + loader

Status: capability contract derived from spec.md v1.0 (frozen). No code yet.
Owns: FR-01. Tests: T01, T02, T03.
Later module/test area: `src/fit_cv/models.py`, `src/fit_cv/profile.py`; `tests/test_profile.py` (spec.md §5.3).

## Inputs / outputs

- Input: a YAML career profile file (path from CLI/config, spec.md §8.4) and the `schema_version` it declares (spec.md §6.1).
- Output: a validated `CareerProfile` (spec.md §6.2) with `schema_version`, `identity`, `skills`, `experience`, `projects`, `education`, `certifications`, `languages`; nested `EvidenceFact` values (`id`, `text`, `skill_ids`, `metrics`, `tags`, spec.md §6.2) inside experience and projects.
- `fit-cv init` (FR-01, spec.md §7 FR-01) generates a sample profile that passes this same validation and initializes the local `data/` and `output/` directories (spec.md §5.3, §7 FR-01).
- The loader is read-only during a run: pipeline execution never modifies the authoritative profile (spec.md §6.1, §11 "Source profile corruption").

## Normative rules

- The profile must support multiple professional roles, employment history, independent projects, freelance work, education, certifications and languages (spec.md §6.1); non-linear histories are first-class, not an edge case.
- IDs must be unique across skills, experience/projects, education and every evidence fact (spec.md §6.1). Duplicate evidence IDs are rejected (T02).
- All skill references must resolve: every `skill_ids` entry on a fact names an existing skill `id` (spec.md §6.1). Unresolvable references are rejected with an actionable message (T03; FR-01 acceptance, spec.md §7 FR-01).
- Dates must be valid (spec.md §6.1); date strings follow the example shape `YYYY-MM` with an optional end date.
- Unknown schema fields must be rejected (spec.md §6.1). Models use strict field validation, constrained numerical values and enumerations where applicable (spec.md §6.2).
- YAML is parsed with a safe parser plus strict schema validation (spec.md §11 "Unsafe YAML"); arbitrary YAML tags/objects are invalid input, never executed or silently accepted.
- Only the user can modify the authoritative profile (spec.md §6.1). The system validates claims against user-provided information; it does not independently verify employment history or qualifications (spec.md §6.1) — that limitation is stated, not hidden.
- `fit-cv init` never silently overwrites an existing profile (spec.md §7 FR-01). Refusing, or writing only to an explicitly named new path, are the compliant behaviours; overwriting in place is not.
- Private profile files are excluded from Git (spec.md §7 FR-01; `data/` is git-ignored, spec.md §5.3). Invalid references produce actionable error messages that name the offending id/field (spec.md §7 FR-01, §13 "Usability").

## Failure / exit behaviour

- Invalid profile (schema violation, duplicate id, unresolved skill reference, invalid date, unknown field, unsafe YAML): refuse to load, exit `2` (invalid input or configuration, spec.md §8.3). Nothing downstream runs; no partial profile is used.
- `fit-cv init` onto an existing profile: refuse (exit `2`, spec.md §8.3) rather than overwrite (spec.md §7 FR-01).

## Invariant guards

- Evidence is the only source of claims: facts carry stable `id`s (`fact_...`) that every later claim references (spec.md §6.4, §7 FR-06 E001); the loader is where those ids become trustworthy.
- Aliases live in the profile (closed decision "Matching strategy"): skill `aliases` (spec.md §6.1 example) are the only approved synonym mappings the matcher may use.
- Secret handling: the profile contains personal data, not credentials. No API key is ever read from, written to, or logged with the profile (spec.md §8.4, §11); `GEMINI_API_KEY` comes from the process environment only.
- The profile is never sent wholesale to the model: only the career evidence necessary for a task may leave the process, and names/phone/email/unrelated personal details are excluded from model requests (spec.md §11). Identity fields are assembled into the final PDF locally (spec.md §11).

## Test mapping

- T01 valid career profile accepted (spec.md §12.2) — the fictional fixture profile (M1) validates clean.
- T02 duplicate evidence ID rejected (spec.md §12.2).
- T03 invalid skill reference rejected (spec.md §12.2), exit `2`.
- FR-01 acceptance (spec.md §7 FR-01): generated sample passes validation; existing profile not overwritten; private files git-excluded; invalid references actionable.

## Open points

None owned here. Skill-reference resolution and id uniqueness are fully frozen by spec.md §6.1. Summary construction from profile content is decided in `05-strict-assembly-verification.md`, not here.
