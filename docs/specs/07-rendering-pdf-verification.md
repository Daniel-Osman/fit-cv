# 07 — Rendering + PDF verification

Status: capability contract derived from spec.md v1.0 (frozen). No code yet.
Owns: FR-08, FR-09. Tests: T17, T18, T19.
Later module/test area: `src/fit_cv/render.py`, `src/fit_cv/templates/resume.typ`; `tests/test_render.py` (spec.md §5.3).

## Inputs / outputs

- Input: an audited `TailoredCV` (spec.md §6.2) that passed `05-strict-assembly-verification.md` (plus `06-assisted-rewriting-approval.md` approval if assisted). Rendering never happens on an unvalidated resume (spec.md §10 order).
- Outputs: `resume.pdf` compiled to a temporary path first (spec.md §10 `render_to_temporary_pdf`), then published to the run directory only after verification passes (spec.md §7 FR-10). Temporary rendering files are cleaned up (spec.md §7 FR-10).
- Verification output: pass/fail per FR-09 check, folded into the run result and `audit.json` (spec.md §7 FR-10, §7 FR-09).

## Normative rules — rendering (FR-08)

- One Typst template, professional ATS-oriented design, professional summary/skills/experience/projects/education sections per the frozen example (spec.md §7 FR-08).
- Template properties (spec.md §7 FR-08 table): A4 paper; single column; bundled or reliably available professional font; body 10–11 pt; margins 15–20 mm; maximum length one page; no graphics; no skill progress bars; standard machine-readable section headings; selectable/extractable text; clickable links.
- Font choice is closed (decision "PDF typography"): Typst built-in Libertinus for body and headings, no bundled font files, no font download. (This resolves the FR-08 "bundled or reliably available" wording for this build.)
- **Typst structured-data-only invariant:** pass structured data to the template; never interpolate untrusted AI-generated text directly into executable Typst source (spec.md §7 FR-08). Fixed template receiving structured data (spec.md §11 "Typst injection"). The renderer generates no resume content (spec.md §5.2: Renderer prohibited behaviour is "Generating resume content").
- Page overflow: remove lowest-ranked optional content (spec.md §7 FR-08 table). If the document cannot fit after removing optional content, fail with an actionable warning rather than silently shrinking text to an unreadable size (spec.md §7 FR-08). The 10–11 pt body range (spec.md §7 FR-08) is the readability floor: shrinking below 10 pt is that silent shrink and is prohibited.

## Normative rules — PDF verification (FR-09)

- After rendering, use `pypdf` to verify: text extraction works, page count (exactly one page, spec.md §7 FR-08), required headings, contact information, numerical metrics, and expected claim content (spec.md §7 FR-09).
- The generated resume must pass these checks before being marked successful (spec.md §7 FR-09). Expected claim content is checked against the audited `TailoredCV`, not against model intentions.
- Wording: reports say **ATS readiness**, never guaranteed compatibility with commercial ATS products (spec.md §7 FR-09).
- Offline: verification and rendering work offline (spec.md §13).

## Failure / exit behaviour

- Typst compile failure, or any FR-09 check failing: exit `6` (PDF rendering or verification failure, spec.md §8.3). No successful PDF is published (T19); the temporary render is discarded/cleaned (spec.md §7 FR-10).
- Overflow that survives optional-content removal: actionable failure, exit `6` (spec.md §7 FR-08, §8.3). Overflow reducible by removing optional content: reduce and re-verify (T18).
- Rendering into the destination is never in-place over a previous successful artifact on failure: publish-after-verify is the ordering contract (spec.md §10, §7 FR-10).

## Invariant guards

- Structured-data-only rendering (above): the template is fixed; resume text arrives as data values, escaped by the Typst binding, never as source code (spec.md §7 FR-08, §11).
- Verify-before-publish: a PDF that fails text extraction, page count, headings, contact info, metrics or claim content is not a result (spec.md §7 FR-09, T19).
- Identity details (name, phone, email) exist only in the locally assembled PDF, never in model payloads (spec.md §11) — rendering is their first appearance outside the profile.
- One page is a hard property of the artifact, checked, not hoped for (spec.md §7 FR-08 table, §1.4).

## Test mapping

- T17 valid resume PDF passes readability checks (spec.md §12.2).
- T18 PDF overflow reduces optional content or fails actionably (spec.md §12.2).
- T19 failed verification publishes no successful PDF (spec.md §12.2).

## Open points (interim behaviour until Daniel answers in `docs/gate/decisions.md`)

- **Section-selection / overflow ranking** (open): spec.md §7 FR-08 freezes the rule "remove lowest-ranked optional content" and spec.md §14 M2 freezes "evidence ranking" as a deliverable, but no ranking formula, and no optional-vs-required section list, is frozen. Interim: ranking is deterministic and must reuse the M2 evidence ranking from `04-matching-scoring.md` (lowest-ranked first out); core sections (identity/contact, experience claims backed by evidence) are not optional content; only ranked-down claims/sections may be dropped, and dropping is reported in the audit. The exact ranking key and per-section optionality are Daniel's to set (see open decision row).
