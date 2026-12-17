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

Publish ordering: compile to a temp PDF first, move to the destination
only on success. A failed compile raises and leaves no file at the
destination (and never touches a previously published PDF).
"""

from __future__ import annotations

import json
import shutil
import tempfile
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


def render_audited_resume(
    profile: CareerProfile,
    tailored: TailoredCV,
    audit: AuditResult,
    output_path: str | Path,
) -> RenderOutcome:
    """Render an audited `TailoredCV` to exactly one page at *output_path*.

    Drops lowest-ranked optional (project-parent) claims, per adopted
    Q-04, until the compiled PDF fits one page; every drop is warned on
    the returned audit copy. Raises `ValueError` on a failed audit and
    `RenderOverflowError` when core content alone still overflows.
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
            _compile_data(data, candidate)
            pages = _page_count(candidate)
            if pages == 1:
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
