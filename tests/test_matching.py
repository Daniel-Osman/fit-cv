"""Tests for fit-cv matching models + source-quote gate (M2-2; T06).

Contract: docs/specs/03-job-extraction.md, docs/specs/04-matching-scoring.md,
frozen spec.md §6.2/§6.3/FR-04, tasks/todo.md M2-2.
Public API under test:
    fit_cv.models.JobRequirement, JobSpec, RequirementMatch, FitScore
    fit_cv.models.SourceQuoteError (subclass of ValueError)
    fit_cv.models.quote_in_text(quote, text) -> bool
    fit_cv.models.validate_source_quotes(job_spec, cleaned_text) -> JobSpec
"""

from __future__ import annotations

import pytest
from pydantic import ValidationError


def _api():
    """Import the locked public API lazily so every test reports the same surface."""
    from fit_cv.models import (
        FitScore,
        JobRequirement,
        JobSpec,
        RequirementMatch,
        SourceQuoteError,
        quote_in_text,
        validate_source_quotes,
    )

    return (
        JobRequirement,
        JobSpec,
        RequirementMatch,
        FitScore,
        SourceQuoteError,
        quote_in_text,
        validate_source_quotes,
    )


def _requirement_dict(**overrides):
    data = {
        "id": "req_001",
        "description": "Python development",
        "category": "technical_skill",
        "priority": "required",
        "source_quote": "Strong Python development skills",
    }
    data.update(overrides)
    return data


def _spec_dict(**overrides):
    data = {
        "title": "Backend Developer",
        "company": "Northwind Robotics",
        "requirements": [_requirement_dict()],
        "source_hash": "a" * 64,
    }
    data.update(overrides)
    return data


def _spec(JobRequirement, JobSpec, **requirement_overrides):
    requirement = JobRequirement(**_requirement_dict(**requirement_overrides))
    return JobSpec(**_spec_dict(requirements=[requirement]))


def _match_dict(**overrides):
    data = {
        "requirement_id": "req_001",
        "status": "matched",
        "evidence_ids": ["fact_001"],
        "reason": "Exact skill match on Python",
    }
    data.update(overrides)
    return data


def _fit_score_dict(**overrides):
    data = {
        "score": 0.76,
        "coverage": 0.76,
        "matches": [_match_dict()],
        "mandatory_gaps": [],
    }
    data.update(overrides)
    return data


# ---------------------------------------------------------------------------
# Strict model construction
# ---------------------------------------------------------------------------


def test_valid_job_spec_and_requirement_construct():
    JobRequirement, JobSpec, _RequirementMatch, _FitScore, _Err, _qit, _validate = (
        _api()
    )

    requirement = JobRequirement(**_requirement_dict())
    spec = JobSpec(**_spec_dict(requirements=[requirement]))

    assert isinstance(requirement, JobRequirement)
    assert isinstance(spec, JobSpec)
    assert spec.title == "Backend Developer"
    assert spec.company == "Northwind Robotics"
    assert spec.source_hash == "a" * 64
    assert len(spec.requirements) == 1
    assert spec.requirements[0].id == "req_001"
    assert spec.requirements[0].description == "Python development"
    assert spec.requirements[0].category == "technical_skill"
    assert spec.requirements[0].priority == "required"
    assert spec.requirements[0].source_quote == "Strong Python development skills"


@pytest.mark.parametrize(
    "category",
    [
        "technical_skill",
        "responsibility",
        "experience_seniority",
        "preferred_qualification",
        "domain_familiarity",
    ],
)
def test_job_requirement_accepts_each_category(category):
    JobRequirement, *_ = _api()

    requirement = JobRequirement(**_requirement_dict(category=category))

    assert requirement.category == category


@pytest.mark.parametrize("priority", ["mandatory", "required", "preferred"])
def test_job_requirement_accepts_each_priority(priority):
    JobRequirement, *_ = _api()

    requirement = JobRequirement(**_requirement_dict(priority=priority))

    assert requirement.priority == priority


def test_job_spec_title_and_company_none_preserved():
    _JobRequirement, JobSpec, *_ = _api()

    spec = JobSpec(**_spec_dict(title=None, company=None))

    assert spec.title is None, "unknown title must be preserved as None, never invented"
    assert spec.company is None, (
        "unknown company must be preserved as None, never invented"
    )


def test_job_spec_title_and_company_are_required_fields():
    _JobRequirement, JobSpec, *_ = _api()

    with pytest.raises(ValidationError):
        JobSpec(**{k: v for k, v in _spec_dict().items() if k != "title"})

    with pytest.raises(ValidationError):
        JobSpec(**{k: v for k, v in _spec_dict().items() if k != "company"})


def test_job_spec_unknown_field_refused():
    _JobRequirement, JobSpec, *_ = _api()

    with pytest.raises(ValidationError):
        JobSpec(**_spec_dict(unexpected_field="bogus"))


def test_job_requirement_unknown_field_refused():
    JobRequirement, *_ = _api()

    with pytest.raises(ValidationError):
        JobRequirement(**_requirement_dict(unexpected_field="bogus"))


def test_job_requirement_bad_category_refused():
    JobRequirement, *_ = _api()

    with pytest.raises(ValidationError):
        JobRequirement(**_requirement_dict(category="not_a_category"))

    with pytest.raises(ValidationError):
        JobRequirement(**_requirement_dict(category="Technical Skill"))


def test_job_requirement_bad_priority_refused():
    JobRequirement, *_ = _api()

    with pytest.raises(ValidationError):
        JobRequirement(**_requirement_dict(priority="optional"))

    with pytest.raises(ValidationError):
        JobRequirement(**_requirement_dict(priority="Required"))


@pytest.mark.parametrize(
    "overrides",
    [
        {"title": 123},
        {"company": 456},
        {"requirements": "x"},
        {"requirements": ["x"]},
        {"source_hash": 123},
    ],
)
def test_job_spec_wrong_types_refused(overrides):
    _JobRequirement, JobSpec, *_ = _api()

    with pytest.raises(ValidationError):
        JobSpec(**_spec_dict(**overrides))


@pytest.mark.parametrize(
    "overrides",
    [
        {"id": 1},
        {"description": 123},
        {"category": 1},
        {"priority": 1},
        {"source_quote": 123},
    ],
)
def test_job_requirement_wrong_types_refused(overrides):
    JobRequirement, *_ = _api()

    with pytest.raises(ValidationError):
        JobRequirement(**_requirement_dict(**overrides))


def test_job_requirement_empty_source_quote_refused():
    JobRequirement, *_ = _api()

    with pytest.raises(ValidationError):
        JobRequirement(**_requirement_dict(source_quote=""))


@pytest.mark.parametrize("quote", ["   ", "\n\t  \n", " \t "])
def test_job_requirement_whitespace_only_source_quote_refused(quote):
    JobRequirement, *_ = _api()

    with pytest.raises(ValidationError):
        JobRequirement(**_requirement_dict(source_quote=quote))


def test_valid_requirement_match_constructs():
    _JobRequirement, _JobSpec, RequirementMatch, *_ = _api()

    match = RequirementMatch(**_match_dict())

    assert isinstance(match, RequirementMatch)
    assert match.requirement_id == "req_001"
    assert match.status == "matched"
    assert match.evidence_ids == ["fact_001"]
    assert match.reason == "Exact skill match on Python"


@pytest.mark.parametrize("status", ["matched", "partial", "unknown", "unmet"])
def test_requirement_match_accepts_each_status(status):
    _JobRequirement, _JobSpec, RequirementMatch, *_ = _api()

    match = RequirementMatch(**_match_dict(status=status))

    assert match.status == status


def test_requirement_match_bad_status_refused():
    _JobRequirement, _JobSpec, RequirementMatch, *_ = _api()

    with pytest.raises(ValidationError):
        RequirementMatch(**_match_dict(status="missing"))

    with pytest.raises(ValidationError):
        RequirementMatch(**_match_dict(status="Matched"))


def test_requirement_match_unknown_field_and_wrong_types_refused():
    _JobRequirement, _JobSpec, RequirementMatch, *_ = _api()

    with pytest.raises(ValidationError):
        RequirementMatch(**_match_dict(unexpected_field="bogus"))

    for overrides in (
        {"requirement_id": 1},
        {"evidence_ids": "fact_001"},
        {"reason": 5},
    ):
        with pytest.raises(ValidationError):
            RequirementMatch(**_match_dict(**overrides))


def test_valid_fit_score_constructs_with_score_and_none_distinct():
    _JobRequirement, _JobSpec, _RequirementMatch, FitScore, *_ = _api()

    scored = FitScore(**_fit_score_dict(score=0.76, coverage=0.76))
    unavailable = FitScore(**_fit_score_dict(score=None, coverage=0.76))

    assert isinstance(scored, FitScore)
    assert isinstance(unavailable, FitScore)
    assert scored.score == 0.76
    assert unavailable.score is None
    assert scored.score is not None, "a numeric score must not collapse to None"
    assert unavailable.score != 0.0, (
        "unavailable score (None) must be distinct from a zero score"
    )
    for instance in (scored, unavailable):
        assert instance.coverage == 0.76
        assert len(instance.matches) == 1
        assert isinstance(instance.matches[0], _RequirementMatch)
        assert instance.mandatory_gaps == []


def test_fit_score_mandatory_gaps_preserved():
    _JobRequirement, _JobSpec, _RequirementMatch, FitScore, *_ = _api()

    score = FitScore(**_fit_score_dict(mandatory_gaps=["req_009"]))

    assert score.mandatory_gaps == ["req_009"]


def test_fit_score_unknown_field_and_wrong_types_refused():
    _JobRequirement, _JobSpec, _RequirementMatch, FitScore, *_ = _api()

    with pytest.raises(ValidationError):
        FitScore(**_fit_score_dict(unexpected_field="bogus"))

    for overrides in (
        {"score": "76"},
        {"coverage": "0.76"},
        {"matches": "x"},
        {"mandatory_gaps": "req_009"},
    ):
        with pytest.raises(ValidationError):
            FitScore(**_fit_score_dict(**overrides))


# ---------------------------------------------------------------------------
# Source-quote gate — quote_in_text
# ---------------------------------------------------------------------------


def test_quote_in_text_exact_match_true():
    *_rest, quote_in_text, _validate = _api()
    text = (
        "We are hiring a Backend Developer. Requirements: Strong Python "
        "development skills and SQL experience."
    )

    assert quote_in_text("Strong Python development skills", text) is True


def test_quote_in_text_whitespace_variant_true():
    *_rest, quote_in_text, _validate = _api()

    # Quote carries extra spaces/newlines; text is single-spaced.
    text = "We are hiring. Strong Python development skills are required."
    assert quote_in_text("Strong Python  development\nskills", text) is True, (
        "internal whitespace differences in the quote must collapse before matching"
    )

    # Quote is single-spaced; text carries line breaks and double spaces.
    wrapped_text = (
        "We are hiring. Strong Python\n\n  development   skills are required."
    )
    assert quote_in_text("Strong Python development skills", wrapped_text) is True, (
        "internal whitespace differences in the text must collapse before matching"
    )

    # Tabs collapse the same way.
    tabbed_text = "Requirements:\tStrong Python\tdevelopment skills"
    assert quote_in_text("Strong Python development\nskills", tabbed_text) is True


def test_quote_in_text_case_different_false():
    *_rest, quote_in_text, _validate = _api()
    text = "Requirements: Strong Python development skills are required."

    assert quote_in_text("strong python development skills", text) is False
    assert quote_in_text("STRONG PYTHON DEVELOPMENT SKILLS", text) is False


def test_quote_in_text_changed_word_false():
    *_rest, quote_in_text, _validate = _api()
    text = "Requirements: Strong Python development skills are required."

    assert quote_in_text("Strong Python development background", text) is False
    assert quote_in_text("Strong Java development skills", text) is False


@pytest.mark.parametrize("quote", ["", " ", "   ", "\n\t "])
def test_quote_in_text_empty_or_whitespace_only_false(quote):
    *_rest, quote_in_text, _validate = _api()
    text = "Requirements: Strong Python development skills are required."

    assert quote_in_text(quote, text) is False


def test_quote_in_text_quote_longer_than_text_false():
    *_rest, quote_in_text, _validate = _api()

    assert quote_in_text("Strong Python development skills", "Python") is False
    assert quote_in_text("Strong Python development skills", "") is False
    assert quote_in_text("Long quote matching nothing here", "Short text") is False


# ---------------------------------------------------------------------------
# Source-quote gate — validate_source_quotes
# ---------------------------------------------------------------------------


def test_validate_source_quotes_exact_quote_returns_same_spec_object():
    JobRequirement, JobSpec, _RM, _FS, SourceQuoteError, _qit, validate = _api()
    spec = _spec(JobRequirement, JobSpec)
    text = (
        "Job opening: Backend Developer at Northwind Robotics.\n"
        "Requirements: Strong Python development skills.\n"
        "Nice to have: Kubernetes experience is a plus."
    )

    result = validate(spec, text)

    assert isinstance(result, JobSpec)
    assert result is spec, "a verified spec must be returned unchanged (same object)"
    assert issubclass(SourceQuoteError, ValueError)


def test_validate_source_quotes_whitespace_variant_passes():
    JobRequirement, JobSpec, _RM, _FS, _Err, _qit, validate = _api()
    spec = _spec(
        JobRequirement,
        JobSpec,
        source_quote="Strong Python  development\nskills",
    )
    text = (
        "Job opening: Backend Developer at Northwind Robotics.\n"
        "Requirements: Strong Python development skills.\n"
    )

    result = validate(spec, text)

    assert result is spec


def test_validate_source_quotes_quote_inside_longer_text_passes():
    JobRequirement, JobSpec, _RM, _FS, _Err, _qit, validate = _api()
    spec = _spec(
        JobRequirement,
        JobSpec,
        source_quote="Kubernetes experience is a plus",
    )
    text = (
        "Northwind Robotics builds warehouse robots.\n"
        "About the role: we need a Backend Developer.\n"
        "Must have: Strong Python development skills.\n"
        "Nice to have: Kubernetes experience is a plus for this team.\n"
        "Applications close Friday."
    )

    result = validate(spec, text)

    assert result is spec


def test_validate_source_quotes_case_different_quote_rejected_naming_id():
    JobRequirement, JobSpec, _RM, _FS, SourceQuoteError, _qit, validate = _api()
    spec = _spec(
        JobRequirement,
        JobSpec,
        id="req_case_01",
        source_quote="strong python development skills",
    )
    text = "Requirements: Strong Python development skills."

    with pytest.raises(SourceQuoteError) as excinfo:
        validate(spec, text)

    assert isinstance(excinfo.value, ValueError)
    assert "req_case_01" in str(excinfo.value), (
        f"error message must name the offending requirement id: {excinfo.value}"
    )


def test_validate_source_quotes_changed_word_rejected_naming_id():
    JobRequirement, JobSpec, _RM, _FS, SourceQuoteError, _qit, validate = _api()
    spec = _spec(
        JobRequirement,
        JobSpec,
        id="req_word_02",
        source_quote="Strong Python development background",
    )
    text = "Requirements: Strong Python development skills."

    with pytest.raises(SourceQuoteError) as excinfo:
        validate(spec, text)

    assert isinstance(excinfo.value, ValueError)
    assert "req_word_02" in str(excinfo.value), (
        f"error message must name the offending requirement id: {excinfo.value}"
    )


def test_validate_source_quotes_multiple_requirements_one_bad_names_only_bad_id():
    JobRequirement, JobSpec, _RM, _FS, SourceQuoteError, _qit, validate = _api()
    good = JobRequirement(
        **_requirement_dict(
            id="req_good_001",
            source_quote="Strong Python development skills",
        )
    )
    bad = JobRequirement(
        **_requirement_dict(
            id="req_bad_002",
            description="Kubernetes experience",
            source_quote="Kubernetes experience is mandatory",
        )
    )
    spec = JobSpec(**_spec_dict(requirements=[good, bad]))
    text = (
        "Requirements: Strong Python development skills.\n"
        "Nice to have: Kubernetes experience is a plus."
    )

    with pytest.raises(SourceQuoteError) as excinfo:
        validate(spec, text)

    message = str(excinfo.value)
    assert isinstance(excinfo.value, ValueError)
    assert "req_bad_002" in message, (
        f"error message must name the offending requirement id: {message}"
    )
    assert "req_good_001" not in message, (
        f"error message must name only the offending requirement id(s): {message}"
    )
