"""fit-cv rendering (M1-5; contract docs/specs/07-rendering-pdf-verification.md, FR-08).

`build_resume_data` turns a validated `CareerProfile` into deterministic,
JSON-serialisable structured data in profile order (no ranking/selection —
that is M2/M3; no summary section — open decision row). `render_resume`
compiles the one fixed Typst template with that data: the data reaches the
template as a JSON file (`json()` in Typst), never as interpolated Typst
source, so hostile text stays data (FR-08 structured-data-only invariant;
typst 0.15.2 mechanism probed before implementation — `json()` beside a
template copy, `TypstError` on missing keys).

Publish ordering: compile to a temp PDF first, move to the destination only
on success. A failed compile raises and leaves no file at the destination
(and never touches a previously published PDF).
"""

from __future__ import annotations

import json
import shutil
import tempfile
from pathlib import Path
from typing import Any

import typst

from fit_cv.models import CareerProfile

_TEMPLATE_PATH = Path(__file__).parent / "templates" / "resume.typ"


def build_resume_data(profile: CareerProfile) -> dict[str, Any]:
    """Pure profile -> structured data mapping (profile order, JSON-serialisable)."""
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
        "skills": [skill.name for skill in profile.skills],
        "experience": [
            {
                "role": entry.role,
                "company": entry.company,
                "start_date": entry.start_date,
                "end_date": entry.end_date,
                "facts": [fact.text for fact in entry.achievements],
            }
            for entry in profile.experience
        ],
        "projects": [
            {
                "name": entry.name,
                "url": entry.url,
                "facts": [fact.text for fact in entry.achievements],
            }
            for entry in profile.projects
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


def render_resume(data: dict[str, Any], output_path: str | Path) -> Path:
    """Compile the fixed template with *data*; write the PDF to *output_path*.

    Creates parent directories, returns the written path, and raises on any
    compile failure (`typst.TypstError`) leaving no partial PDF behind.
    """
    output = Path(output_path)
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
