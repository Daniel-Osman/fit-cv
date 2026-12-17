"""fit-cv rendering (M1-5 + M4-1; contract
docs/specs/07-rendering-pdf-verification.md, FR-08).

`build_resume_data(profile, tailored)` turns a profile plus an audited
`TailoredCV` into deterministic, JSON-serialisable structured data for
the fixed template. Recorded M4-1 choices: identity/contact and
professional titles come from the `CareerProfile` (`TailoredCV` §6.2
carries no identity — never invented); skills follow
`tailored.skill_ids` order; experience/project entry headers come from
the profile entries and their facts are the selected claims grouped by
evidence-fact parent (entries with no claims omitted);
education/certifications/languages pass through from the profile as in
M1. The tailored summary/title are not rendered (the fixed template has
no summary section; mechanism unchanged). `render_resume` compiles the
one fixed Typst template with that data: the data reaches the template
as a JSON file (`json()` in Typst), never as interpolated Typst source,
so hostile text stays data (FR-08 structured-data-only invariant;
typst 0.15.2 mechanism probed before implementation — `json()` beside a
template copy, `TypstError` on missing keys).

Overflow (adopted Q-04, spec 07): `render_audited_resume` requires a
passed audit (`ValueError` otherwise — rendering never happens on an
unvalidated resume). Detection is real, on the compiled artifact:
compile a candidate, count its pages with pypdf, and while it exceeds
one page drop the lowest-ranked optional claim and recompile.
Optional = claims whose evidence facts all belong to project entries;
lowest-ranked = last in `selected_claims` order (the selection order
carries the M2 evidence ranking). Core content — identity/contact and
experience-parent claims — is never dropped; passthrough sections
outside the claim pool are not dropped in M4-1 (recorded scope). Every
drop is reported on the frozen `AuditResult` shape: a copied audit
with one warning per drop (`render overflow drop: [...] dropped to fit
one page`), plus `RenderOutcome.dropped_evidence_ids`. Still
overflowing with the optional pool empty raises `RenderOverflowError`
(a `ValueError`; the exit-6 twin lands in M4-2 — no CLI wiring here)
and writes nothing. Body text stays at the template's 10pt; it is
never shrunk.

FR-09 verification (M4-2): `verify_resume_pdf` checks the compiled
artifact with pypdf — text extraction works, exactly one page,
required headings (the template's unconditional headings plus
skills/certifications/languages headings when expected content
carries them), contact information, numerical metrics from expected
claims, and expected claim content. Expected content is checked
against the audited `TailoredCV` plus profile identity/contact —
never model intentions — excluding claims dropped by the overflow
loop. Matching is whitespace-collapsed and casefolded (punctuation
exact; metric tokens comma-insensitive). Failures aggregate in the
fixed check order extraction/pages/headings/contact/metrics/claims.
`render_audited_resume` verifies the one-page temp candidate and
publishes only on pass; any verification failure or Typst compile
failure raises `PdfVerificationError` (the exit-6 twin; CLI wiring
is M4-3), leaving any prior destination byte-untouched and temp
renders cleaned. Wording says "ATS readiness" only.

Publish ordering: compile to a temp PDF first, move to the destination
only on success. A failed compile raises and leaves no file at the
destination (and never touches a previously published PDF), except
inside `render_audited_resume` where it is wrapped as above.
"""

from __future__ import annotations

import json
import re
import shutil
import tempfile
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import typst
from pypdf import PdfReader

from fit_cv.models import AuditResult, CareerProfile, TailoredCV

_TEMPLATE_PATH = Path(__file__).parent / "templates" / "resume.typ"


class RenderOverflowError(ValueError):
    """Audited CV still exceeds one page after dropping optional content."""


@dataclass(frozen=True)
class RenderOutcome:
    """Result of `render_audited_resume`: published PDF, audit copy with
    drop warnings appended, and dropped claim evidence ids in drop order."""

    pdf_path: Path
    audit: AuditResult
    dropped_evidence_ids: tuple[str, ...]


@dataclass(frozen=True)
class PdfVerification:
    """FR-09 result: aggregate pass flag, failed check names in fixed
    order, and one violation message per failure found."""

    passed: bool
    failed_checks: tuple[str, ...]
    violations: tuple[str, ...]


class PdfVerificationError(ValueError):
    """FR-09 verification (or audited-render compile) failure.

    `.verification` carries the aggregated `PdfVerification` for
    check failures and is None for compile failures."""

    def __init__(
        self, message: str, *, verification: PdfVerification | None = None
    ) -> None:
        super().__init__(message)
        self.verification = verification


def build_resume_data(profile: CareerProfile, tailored: TailoredCV) -> dict[str, Any]:
    """Pure profile + tailored CV -> structured data (JSON-serialisable)."""
    skill_names = {skill.id: skill.name for skill in profile.skills}
    skills: list[str] = []
    for skill_id in tailored.skill_ids:
        if skill_id not in skill_names:
            raise ValueError(f"tailored skill id {skill_id!r} not in profile")
        skills.append(skill_names[skill_id])

    parent_entry_by_fact: dict[str, str] = {}
    for entry in profile.experience:
        for fact in entry.achievements:
            parent_entry_by_fact[fact.id] = entry.id
    for entry in profile.projects:
        for fact in entry.achievements:
            parent_entry_by_fact[fact.id] = entry.id

    facts_by_entry: dict[str, list[str]] = {}
    seen: set[tuple[int, str]] = set()
    for index, claim in enumerate(tailored.selected_claims):
        for evidence_id in claim.evidence_ids:
            entry_id = parent_entry_by_fact.get(evidence_id)
            if entry_id is None:
                raise ValueError(
                    f"claim {index} evidence id {evidence_id!r} not in profile"
                )
            key = (index, entry_id)
            if key in seen:
                continue
            seen.add(key)
            facts_by_entry.setdefault(entry_id, []).append(claim.text)

    return {
        "identity": {
            "name": profile.identity.name,
            "email": profile.identity.email,
            "phone": profile.identity.phone,
            "location": profile.identity.location,
            "links": [
                {"label": label, "url": url}
                for label, url in profile.identity.links.items()
            ],
        },
        "professional_titles": list(profile.professional_titles),
        "skills": skills,
        "experience": [
            {
                "role": entry.role,
                "company": entry.company,
                "start_date": entry.start_date,
                "end_date": entry.end_date,
                "facts": facts_by_entry[entry.id],
            }
            for entry in profile.experience
            if entry.id in facts_by_entry
        ],
        "projects": [
            {
                "name": entry.name,
                "url": entry.url,
                "facts": facts_by_entry[entry.id],
            }
            for entry in profile.projects
            if entry.id in facts_by_entry
        ],
        "education": [
            {
                "institution": entry.institution,
                "qualification": entry.qualification,
                "graduation_year": entry.graduation_year,
            }
            for entry in profile.education
        ],
        "certifications": [
            {"name": entry.name, "issuer": entry.issuer, "year": entry.year}
            for entry in profile.certifications
        ],
        "languages": [
            {"name": entry.name, "proficiency": entry.proficiency}
            for entry in profile.languages
        ],
    }


def _compile_data(data: dict[str, Any], output: Path) -> Path:
    """Compile the fixed template with *data* into *output* (temp-first:
    the destination is only written after a successful compile)."""
    with tempfile.TemporaryDirectory(prefix="fit-cv-render-") as tmp_dir:
        tmp = Path(tmp_dir)
        (tmp / "resume.json").write_text(
            json.dumps(data, ensure_ascii=False), encoding="utf-8"
        )
        shutil.copyfile(_TEMPLATE_PATH, tmp / "resume.typ")
        compiled = tmp / "resume.pdf"
        typst.compile(str(tmp / "resume.typ"), output=str(compiled))
        output.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(compiled), str(output))
    return output


def render_resume(data: dict[str, Any], output_path: str | Path) -> Path:
    """Compile the fixed template with *data*; write the PDF to *output_path*.

    Creates parent directories, returns the written path, and raises on any
    compile failure (`typst.TypstError`) leaving no partial PDF behind.
    """
    return _compile_data(data, Path(output_path))


def _page_count(pdf_path: Path) -> int:
    return len(PdfReader(str(pdf_path)).pages)


def _collapsed(text: str) -> str:
    return " ".join(text.split()).casefold()


_METRIC_RE = re.compile(r"(?<![A-Za-z0-9])\d[\d,]*(?:\.\d+)?%?(?![A-Za-z0-9])")


def verify_resume_pdf(
    pdf_path: str | Path,
    profile: CareerProfile,
    tailored: TailoredCV,
    *,
    dropped_evidence_ids: Iterable[str] = (),
) -> PdfVerification:
    """FR-09 checks on a compiled PDF against audited expected content.

    Aggregating: every check runs and all failures are collected in
    the fixed order extraction, pages, headings, contact, metrics,
    claims. Expected claims exclude any claim citing a dropped
    evidence id (M4-1 overflow drops are not expected in the PDF).
    """
    failed: list[str] = []
    violations: list[str] = []

    pages = 0
    text = ""
    extraction_ok = True
    try:
        reader = PdfReader(str(pdf_path))
        pages = len(reader.pages)
        text = "".join(page.extract_text() or "" for page in reader.pages)
    except Exception:  # noqa: BLE001 - unreadable artifact: extraction fails
        extraction_ok = False
    if not extraction_ok or not text.strip():
        failed.append("extraction")
        violations.append(
            "FR-09 extraction: PDF text could not be extracted (ATS readiness)"
        )

    if pages != 1:
        failed.append("pages")
        violations.append(
            f"FR-09 pages: expected exactly 1 page, got {pages} (ATS readiness)"
        )

    collapsed = _collapsed(text)

    expected_headings = [
        "PROFESSIONAL EXPERIENCE",
        "SELECTED PROJECTS",
        "EDUCATION",
    ]
    skill_names = {skill.id: skill.name for skill in profile.skills}
    if any(skill_id in skill_names for skill_id in tailored.skill_ids):
        expected_headings.append("TECHNICAL SKILLS")
    if profile.certifications:
        expected_headings.append("CERTIFICATIONS")
    if profile.languages:
        expected_headings.append("LANGUAGES")
    missing_headings = [
        heading for heading in expected_headings if _collapsed(heading) not in collapsed
    ]
    if missing_headings:
        failed.append("headings")
        violations.extend(
            f"FR-09 headings: missing heading {heading!r} (ATS readiness)"
            for heading in missing_headings
        )

    expected_contact = [profile.identity.name, profile.identity.email]
    if profile.identity.phone:
        expected_contact.append(profile.identity.phone)
    if profile.identity.location:
        expected_contact.append(profile.identity.location)
    # Link labels are extracted text; URLs live in PDF link annotations
    # that extract_text does not surface, so labels are the checkable
    # contact content (recorded M4-2).
    expected_contact.extend(profile.identity.links)
    missing_contact = [
        item for item in expected_contact if item and _collapsed(item) not in collapsed
    ]
    if missing_contact:
        failed.append("contact")
        violations.extend(
            f"FR-09 contact: missing contact information {item!r} (ATS readiness)"
            for item in missing_contact
        )

    dropped = set(dropped_evidence_ids)
    expected_claims = [
        claim
        for claim in tailored.selected_claims
        if not any(evidence_id in dropped for evidence_id in claim.evidence_ids)
    ]
    collapsed_no_commas = collapsed.replace(",", "")
    expected_metrics: list[str] = []
    for claim in expected_claims:
        for token in _METRIC_RE.findall(claim.text):
            normalized = token.replace(",", "")
            if normalized not in expected_metrics:
                expected_metrics.append(normalized)
    missing_metrics = [
        metric for metric in expected_metrics if metric not in collapsed_no_commas
    ]
    if missing_metrics:
        failed.append("metrics")
        violations.extend(
            f"FR-09 metrics: missing numerical metric {metric!r} "
            "from claim content (ATS readiness)"
            for metric in missing_metrics
        )

    missing_claims = [
        claim for claim in expected_claims if _collapsed(claim.text) not in collapsed
    ]
    if missing_claims:
        failed.append("claims")
        violations.extend(
            "FR-09 claims: expected claim content absent from PDF: "
            f"{claim.text[:80]!r} (ATS readiness)"
            for claim in missing_claims
        )

    return PdfVerification(
        passed=not failed,
        failed_checks=tuple(failed),
        violations=tuple(violations),
    )


def render_audited_resume(
    profile: CareerProfile,
    tailored: TailoredCV,
    audit: AuditResult,
    output_path: str | Path,
) -> RenderOutcome:
    """Render an audited `TailoredCV` to exactly one page at *output_path*.

    Drops lowest-ranked optional (project-parent) claims, per adopted
    Q-04, until the compiled PDF fits one page; every drop is warned on
    the returned audit copy. The one-page temp candidate is FR-09
    verified against the original audited CV (excluding dropped
    claims) and published only on pass. Raises `ValueError` on a
    failed audit, `RenderOverflowError` when core content alone still
    overflows, and `PdfVerificationError` on verification or compile
    failure — prior destination untouched in every failure path.
    """
    if not audit.passed:
        raise ValueError(
            f"cannot render unaudited TailoredCV: audit failed {audit.violations!r}"
        )
    output = Path(output_path)
    project_fact_ids = {
        fact.id for entry in profile.projects for fact in entry.achievements
    }

    def is_optional(evidence_ids: list[str]) -> bool:
        return bool(evidence_ids) and all(
            evidence_id in project_fact_ids for evidence_id in evidence_ids
        )

    remaining = list(tailored.selected_claims)
    dropped_ids: list[str] = []
    warnings = list(audit.warnings)
    with tempfile.TemporaryDirectory(prefix="fit-cv-render-overflow-") as tmp_dir:
        attempt = 0
        while True:
            current = tailored.model_copy(update={"selected_claims": remaining})
            data = build_resume_data(profile, current)
            candidate = Path(tmp_dir) / f"candidate-{attempt}.pdf"
            attempt += 1
            try:
                _compile_data(data, candidate)
            except typst.TypstError:
                raise PdfVerificationError(
                    "PDF compile failed (ATS readiness): Typst compilation "
                    "error; nothing was published"
                ) from None
            pages = _page_count(candidate)
            if pages == 1:
                verification = verify_resume_pdf(
                    candidate,
                    profile,
                    tailored,
                    dropped_evidence_ids=tuple(dropped_ids),
                )
                if not verification.passed:
                    raise PdfVerificationError(
                        "PDF verification failed (ATS readiness) checks: "
                        + ", ".join(verification.failed_checks),
                        verification=verification,
                    )
                output.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(candidate), str(output))
                return RenderOutcome(
                    pdf_path=output,
                    audit=audit.model_copy(update={"warnings": warnings}),
                    dropped_evidence_ids=tuple(dropped_ids),
                )
            optional = [claim for claim in remaining if is_optional(claim.evidence_ids)]
            if pages < 1 or not optional:
                raise RenderOverflowError(
                    f"render overflow: audited CV still spans {pages} page(s) "
                    f"after dropping {len(dropped_ids)} optional claim(s); "
                    "core content alone exceeds one page — shorten the "
                    "experience claims or profile text (body text stays "
                    "at the 10pt floor)"
                )
            victim = optional[-1]
            remaining.remove(victim)
            dropped_ids.extend(victim.evidence_ids)
            warnings.append(
                f"render overflow drop: {victim.evidence_ids!r} dropped to fit one page"
            )
