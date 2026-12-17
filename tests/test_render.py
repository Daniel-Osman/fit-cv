"""Tests for fit-cv Typst rendering + sample PDF (M1-5; previews T17).

Contract: docs/specs/07-rendering-pdf-verification.md (FR-08),
docs/product/source/spec.md FR-08, tasks/todo.md M1-5.
Public API under test:
    fit_cv.render.build_resume_data(profile, tailored) -> dict
    fit_cv.render.render_resume(data, output_path) -> pathlib.Path
    fit_cv.render.render_audited_resume(profile, tailored, audit, output_path)
        -> RenderOutcome (pdf_path, audit, dropped_evidence_ids)
    fit_cv.render.RenderOverflowError
Fixed template: src/fit_cv/templates/resume.typ
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from pypdf import PdfReader

import fit_cv.render
from fit_cv.models import (
    AuditResult,
    CareerProfile,
    EvidenceFact,
    Experience,
    FitScore,
    Identity,
    Project,
    RequirementMatch,
    Skill,
    TailoredCV,
)
from fit_cv.pipeline import assemble_strict
from fit_cv.profile import load_profile
from fit_cv.verify import verify_cv

REPO_ROOT = Path(__file__).resolve().parents[1]
FIXTURE_PATH = REPO_ROOT / "examples" / "profile.yaml"
TEMPLATE_PATH = REPO_ROOT / "src" / "fit_cv" / "templates" / "resume.typ"

_LONG_CLAIM_SENTENCE = (
    "Delivered reliable reporting workflows across regional teams with careful validation "
    "and consistent documentation for every release cycle while coordinating reviews and "
    "tracking outcomes against clear quality criteria for each stakeholder group and "
    "maintaining detailed records of decisions and follow up actions throughout the year "
)


def _pdf_pages_and_text(pdf_path: Path) -> tuple[int, str]:
    reader = PdfReader(str(pdf_path))
    text = "".join(page.extract_text() or "" for page in reader.pages)
    return len(reader.pages), text


def _strict_tailored(
    profile: CareerProfile, evidence_ids: list[str]
) -> tuple[TailoredCV, AuditResult]:
    """Assemble strict from a single matched requirement and prove the audit passes."""
    fit = FitScore(
        score=75.0,
        coverage=0.5,
        matches=[
            RequirementMatch(
                requirement_id="req_001",
                status="matched",
                evidence_ids=list(evidence_ids),
                reason="fixture evidence for render tests",
            )
        ],
        mandatory_gaps=[],
    )
    tailored = assemble_strict(profile, fit)
    audit = verify_cv(profile, tailored)
    assert audit.passed is True, f"strict fixture audit must pass: {audit.violations}"
    return tailored, audit


def test_sample_pdf_from_fixture(tmp_path: Path):
    profile = load_profile(FIXTURE_PATH)
    tailored, _audit = _strict_tailored(profile, ["fact_001", "fact_002", "fact_003"])

    data = fit_cv.render.build_resume_data(profile, tailored)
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
    profile = load_profile(FIXTURE_PATH)
    tailored, _audit = _strict_tailored(profile, ["fact_001", "fact_002", "fact_003"])
    data = fit_cv.render.build_resume_data(profile, tailored)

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

    tailored, _audit = _strict_tailored(profile, ["fact_001"])
    data = fit_cv.render.build_resume_data(profile, tailored)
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
    profile = load_profile(FIXTURE_PATH)
    tailored, _audit = _strict_tailored(profile, ["fact_001", "fact_002", "fact_003"])
    data = fit_cv.render.build_resume_data(profile, tailored)
    output_path = tmp_path / "nested" / "deep" / "resume.pdf"

    pdf_path = fit_cv.render.render_resume(data, output_path)

    assert Path(pdf_path).is_file(), f"rendered PDF missing at {pdf_path}"
    pages, _text = _pdf_pages_and_text(Path(pdf_path))
    assert pages == 1, f"resume must be exactly one page, got {pages}"


def test_audited_tailored_cv_renders_one_page(tmp_path: Path):
    profile = load_profile(FIXTURE_PATH)
    tailored, audit = _strict_tailored(profile, ["fact_001", "fact_002", "fact_003"])

    output_path = tmp_path / "audited.pdf"
    outcome = fit_cv.render.render_audited_resume(profile, tailored, audit, output_path)

    assert Path(outcome.pdf_path) == output_path
    assert output_path.is_file(), f"rendered PDF missing at {output_path}"
    assert outcome.dropped_evidence_ids == ()
    assert outcome.audit.passed is True, (
        f"audit must stay passed: {outcome.audit.violations}"
    )
    assert outcome.audit.warnings == audit.warnings
    assert outcome.audit.evidence_coverage == audit.evidence_coverage
    assert outcome.audit.review_status == audit.review_status

    pages, text = _pdf_pages_and_text(output_path)
    assert pages == 1, f"audited resume must be exactly one page, got {pages}"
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


def test_overflow_drops_lowest_ranked_project_claims_reports_drops(tmp_path: Path):
    long_text = (_LONG_CLAIM_SENTENCE * 4).strip()
    project_facts = [
        EvidenceFact(
            id=f"pfact_{index:02d}",
            text=f"PROJECTFACT{index:02d} {long_text}.",
            skill_ids=["skill_001"],
        )
        for index in range(1, 7)
    ]
    profile = CareerProfile(
        schema_version=1,
        identity=Identity(name="Overflow Candidate", email="overflow@example.com"),
        professional_titles=[],
        skills=[Skill(id="skill_001", name="Python")],
        experience=[
            Experience(
                id="exp_001",
                role="Engineer",
                company="Core Co",
                start_date="2020-01",
                end_date="2021-01",
                achievements=[
                    EvidenceFact(
                        id="core_001",
                        text="COREFACT delivered core work.",
                        skill_ids=["skill_001"],
                    )
                ],
            )
        ],
        projects=[
            Project(
                id="proj_001",
                name="Overflow Project",
                url=None,
                achievements=project_facts,
            )
        ],
        education=[],
        certifications=[],
        languages=[],
    )
    tailored, audit = _strict_tailored(
        profile, ["core_001", *(fact.id for fact in project_facts)]
    )

    output_path = tmp_path / "overflow.pdf"
    outcome = fit_cv.render.render_audited_resume(profile, tailored, audit, output_path)

    assert Path(outcome.pdf_path) == output_path
    pages, text = _pdf_pages_and_text(output_path)
    assert pages == 1, (
        f"overflowed resume must fit one page after optional drops, got {pages}"
    )
    assert outcome.audit.passed is True, (
        f"audit must stay passed after drops: {outcome.audit.violations}"
    )
    assert outcome.audit.review_status == audit.review_status
    assert outcome.audit.evidence_coverage == audit.evidence_coverage

    project_fact_ids = {fact.id for fact in project_facts}
    project_claims = [
        claim
        for claim in tailored.selected_claims
        if claim.evidence_ids[0] in project_fact_ids
    ]
    assert len(project_claims) == len(project_facts)
    dropped = tuple(outcome.dropped_evidence_ids)
    assert len(dropped) >= 1, "overflow must drop at least one optional project claim"
    assert len(dropped) < len(project_claims), (
        "fixture must remain reducible to one page, not exhaust optional content"
    )
    expected_dropped = tuple(
        claim.evidence_ids[0] for claim in reversed(project_claims)
    )[: len(dropped)]
    assert dropped == expected_dropped, (
        "drops must be the lowest-ranked optional (project) claims in reverse "
        f"selected_claims order: got {dropped}, expected {expected_dropped}"
    )
    kept_project_claims = project_claims[: len(project_claims) - len(dropped)]
    assert [claim.evidence_ids[0] for claim in kept_project_claims] == [
        claim.evidence_ids[0]
        for claim in project_claims
        if claim.evidence_ids[0] not in dropped
    ], "kept project claims must be a prefix of selected_claims order"

    marker_by_fact_id = {"core_001": "COREFACT"}
    for index, fact in enumerate(project_facts, start=1):
        marker_by_fact_id[fact.id] = f"PROJECTFACT{index:02d}"
    for fact_id in dropped:
        marker = marker_by_fact_id[fact_id]
        assert marker not in text, (
            f"dropped claim marker {marker!r} must not render:\n{text}"
        )
    for claim in kept_project_claims:
        marker = marker_by_fact_id[claim.evidence_ids[0]]
        assert marker in text, (
            f"kept project claim marker {marker!r} missing from PDF:\n{text}"
        )
    assert "COREFACT" in text, f"core experience marker must render:\n{text}"
    assert "overflow@example.com" in text, f"identity email must render:\n{text}"

    drop_warnings = [
        warning
        for warning in outcome.audit.warnings
        if "render overflow drop:" in warning
    ]
    assert len(drop_warnings) == len(dropped), (
        "one render overflow drop warning per dropped claim expected: "
        f"{outcome.audit.warnings!r}"
    )
    for fact_id in dropped:
        expected_fragment = (
            f"render overflow drop: {[fact_id]!r} dropped to fit one page"
        )
        assert any(expected_fragment in warning for warning in drop_warnings), (
            f"drop warning for {fact_id!r} missing {expected_fragment!r}: "
            f"{outcome.audit.warnings!r}"
        )

    template = TEMPLATE_PATH.read_text(encoding="utf-8")
    assert "size: 10pt" in template, (
        "template body size must remain unchanged at 10pt, never shrunk"
    )


def test_still_overflow_core_only_raises_render_overflow(tmp_path: Path):
    long_text = (_LONG_CLAIM_SENTENCE * 6).strip()
    facts = [
        EvidenceFact(
            id=f"efact_{index:02d}",
            text=f"COREFACT{index:02d} {long_text}.",
            skill_ids=["skill_001"],
        )
        for index in range(1, 9)
    ]
    profile = CareerProfile(
        schema_version=1,
        identity=Identity(name="Overflow Candidate", email="overflow@example.com"),
        professional_titles=[],
        skills=[Skill(id="skill_001", name="Python")],
        experience=[
            Experience(
                id="exp_001",
                role="Engineer",
                company="Core Co",
                start_date="2020-01",
                end_date="2021-01",
                achievements=facts,
            )
        ],
        projects=[],
        education=[],
        certifications=[],
        languages=[],
    )
    tailored, audit = _strict_tailored(profile, [fact.id for fact in facts])

    output_path = tmp_path / "core_only.pdf"
    with pytest.raises(fit_cv.render.RenderOverflowError) as excinfo:
        fit_cv.render.render_audited_resume(profile, tailored, audit, output_path)

    assert "one page" in str(excinfo.value), (
        f"overflow error must be actionable about one page, got {excinfo.value!r}"
    )
    assert issubclass(fit_cv.render.RenderOverflowError, ValueError)
    assert not output_path.exists(), (
        f"overflow failure must leave no file at {output_path}"
    )


def test_failed_audit_renders_nothing(tmp_path: Path):
    profile = load_profile(FIXTURE_PATH)
    tailored, _audit = _strict_tailored(profile, ["fact_001", "fact_002", "fact_003"])
    first = tailored.selected_claims[0]
    tampered_claim = first.model_copy(update={"text": first.text + " Extra."})
    tampered = tailored.model_copy(
        update={"selected_claims": [tampered_claim, *tailored.selected_claims[1:]]}
    )
    failed_audit = verify_cv(profile, tampered)
    assert failed_audit.passed is False, "tampered strict claim must fail verification"

    output_path = tmp_path / "failed_audit.pdf"
    with pytest.raises(ValueError):
        fit_cv.render.render_audited_resume(
            profile, tampered, failed_audit, output_path
        )

    assert not output_path.exists(), (
        f"failed audit must render nothing at {output_path}"
    )


def test_audited_hostile_claim_text_renders_as_data(tmp_path: Path):
    hostile_fact = 'He said "ship $5 #now" \\ café — 100%'
    profile = CareerProfile(
        schema_version=1,
        identity=Identity(name="Test Candidate", email="test@example.com"),
        professional_titles=[],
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
    tailored, audit = _strict_tailored(profile, ["fact_001"])

    output_path = tmp_path / "audited_hostile.pdf"
    outcome = fit_cv.render.render_audited_resume(profile, tailored, audit, output_path)

    pages, text = _pdf_pages_and_text(output_path)
    assert pages == 1, f"hostile-strings resume must be one page, got {pages}"
    assert outcome.audit.passed is True
    assert "café" in text, f"unicode text must survive extraction:\n{text}"
    assert "#now" in text, f"Typst-hostile text must be data, not source:\n{text}"
