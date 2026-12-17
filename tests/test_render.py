"""Tests for fit-cv Typst rendering + sample PDF (M1-5; previews T17).

Contract: docs/specs/07-rendering-pdf-verification.md (FR-08),
docs/product/source/spec.md FR-08, tasks/todo.md M1-5.
Public API under test:
    fit_cv.render.build_resume_data(profile) -> dict
    fit_cv.render.render_resume(data, output_path) -> pathlib.Path
Fixed template: src/fit_cv/templates/resume.typ
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from pypdf import PdfReader

import fit_cv.render
from fit_cv.models import (
    CareerProfile,
    EvidenceFact,
    Experience,
    Identity,
    Skill,
)
from fit_cv.profile import load_profile

REPO_ROOT = Path(__file__).resolve().parents[1]
FIXTURE_PATH = REPO_ROOT / "examples" / "profile.yaml"
TEMPLATE_PATH = REPO_ROOT / "src" / "fit_cv" / "templates" / "resume.typ"


def _pdf_pages_and_text(pdf_path: Path) -> tuple[int, str]:
    reader = PdfReader(str(pdf_path))
    text = "".join(page.extract_text() or "" for page in reader.pages)
    return len(reader.pages), text


def test_sample_pdf_from_fixture(tmp_path: Path):
    profile = load_profile(FIXTURE_PATH)

    data = fit_cv.render.build_resume_data(profile)
    assert isinstance(data, dict), "build_resume_data must return a dict"
    json.dumps(data)  # must be JSON-serialisable

    output_path = tmp_path / "resume.pdf"
    pdf_path = fit_cv.render.render_resume(data, output_path)

    assert Path(pdf_path).is_file(), f"rendered PDF missing at {pdf_path}"
    pages, text = _pdf_pages_and_text(Path(pdf_path))
    assert pages == 1, f"resume must be exactly one page, got {pages}"

    for expected in (
        "Alex Smith",
        "alex@example.com",
        "Software Developer",
        "Acme Labs",
        "Built 3 REST APIs using FastAPI and SQL.",
        "Data Analytics Platform",
        "BSc Computer Science",
    ):
        assert expected in text, f"extracted PDF text missing {expected!r}:\n{text}"

    lower = text.lower()
    assert "professional experience" in lower, (
        f"PDF must carry a professional experience heading:\n{text}"
    )
    assert "education" in lower, f"PDF must carry an education heading:\n{text}"


def test_template_contains_no_fixture_strings():
    template = TEMPLATE_PATH.read_text(encoding="utf-8")

    for leaked in (
        "Alex Smith",
        "alex@example.com",
        "Acme Labs",
        "Built 3 REST APIs using FastAPI and SQL.",
        "Data Analytics Platform",
        "BSc Computer Science",
    ):
        assert leaked not in template, (
            f"fixed template must not embed fixture data {leaked!r}"
        )


def test_render_is_deterministic_text(tmp_path: Path):
    data = fit_cv.render.build_resume_data(load_profile(FIXTURE_PATH))

    first_path = fit_cv.render.render_resume(data, tmp_path / "first.pdf")
    second_path = fit_cv.render.render_resume(data, tmp_path / "second.pdf")

    first_pages, first_text = _pdf_pages_and_text(Path(first_path))
    second_pages, second_text = _pdf_pages_and_text(Path(second_path))

    assert first_pages == 1, f"first render must be one page, got {first_pages}"
    assert second_pages == 1, f"second render must be one page, got {second_pages}"
    assert first_text == second_text, "same data must extract identical text"


def test_hostile_strings_render_as_text(tmp_path: Path):
    hostile_fact = 'He said "ship $5 #now" \\ café — 100%'
    profile = CareerProfile(
        schema_version=1,
        identity=Identity(name="Test Candidate", email="test@example.com"),
        skills=[Skill(id="skill_001", name="Python")],
        experience=[
            Experience(
                id="exp_001",
                role="Developer",
                company="Example Co",
                start_date="2024-01",
                achievements=[
                    EvidenceFact(
                        id="fact_001",
                        text=hostile_fact,
                        skill_ids=["skill_001"],
                    )
                ],
            )
        ],
        projects=[],
        education=[],
        certifications=[],
        languages=[],
    )

    data = fit_cv.render.build_resume_data(profile)
    pdf_path = fit_cv.render.render_resume(data, tmp_path / "hostile.pdf")

    pages, text = _pdf_pages_and_text(Path(pdf_path))
    assert pages == 1, f"hostile-strings resume must be one page, got {pages}"
    assert "café" in text, f"unicode text must survive extraction:\n{text}"
    assert "#now" in text, f"Typst-hostile text must be data, not source:\n{text}"


def test_failed_compile_leaves_no_partial_pdf(tmp_path: Path):
    output_path = tmp_path / "should_not_exist.pdf"

    with pytest.raises(Exception):  # noqa: B017 - contract: any exception type
        fit_cv.render.render_resume({}, output_path)

    assert not output_path.exists(), (
        f"failed compile must leave no file at {output_path}"
    )


def test_render_creates_parent_directories(tmp_path: Path):
    data = fit_cv.render.build_resume_data(load_profile(FIXTURE_PATH))
    output_path = tmp_path / "nested" / "deep" / "resume.pdf"

    pdf_path = fit_cv.render.render_resume(data, output_path)

    assert Path(pdf_path).is_file(), f"rendered PDF missing at {pdf_path}"
    pages, _text = _pdf_pages_and_text(Path(pdf_path))
    assert pages == 1, f"resume must be exactly one page, got {pages}"
