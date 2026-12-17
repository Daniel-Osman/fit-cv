"""Tests for fit-cv TailoredCV models + strict assembly (M3-1).

Contract: frozen spec.md §6.2 (lines 315-317, 320), §6.4, FR-05;
docs/specs/05-strict-assembly-verification.md; tasks/todo.md M3-1.
Public API under test:
    fit_cv.models.TailoredClaim, TailoredCV, AuditResult
    fit_cv.pipeline.assemble_strict(profile, fit) -> TailoredCV
"""

from __future__ import annotations

import pytest
from pydantic import ValidationError

# ---------------------------------------------------------------------------
# Lazy public API + fictional fixtures
# ---------------------------------------------------------------------------

_UNICODE_FACT_TEXT = "Shipped Python API \u2014 cut p99 latency 40%"


def _new_api():
    """Import the M3-1 surface lazily so every test reports the same failure."""
    from fit_cv.pipeline import assemble_strict

    from fit_cv.models import AuditResult, TailoredClaim, TailoredCV

    return TailoredClaim, TailoredCV, AuditResult, assemble_strict


def _profile(titles=("Senior Engineer", "Staff Engineer")):
    from fit_cv.models import (
        CareerProfile,
        EvidenceFact,
        Experience,
        Identity,
        Project,
        Skill,
    )

    return CareerProfile(
        schema_version=1,
        identity=Identity(name="Ada Example", email="ada@example.test"),
        professional_titles=list(titles),
        skills=[
            Skill(id="skill_python", name="Python"),
            Skill(id="skill_sql", name="SQL"),
            Skill(id="skill_go", name="Go"),
        ],
        experience=[
            Experience(
                id="exp1",
                role="Backend Engineer",
                company="Northwind Robotics",
                start_date="2020-01",
                end_date="2023-01",
                achievements=[
                    EvidenceFact(
                        id="fact_a",
                        text=_UNICODE_FACT_TEXT,
                        skill_ids=["skill_python"],
                        tags=["api"],
                    ),
                    EvidenceFact(
                        id="fact_b",
                        text="Built SQL pipelines with Python.",
                        skill_ids=["skill_sql", "skill_python"],
                    ),
                ],
            )
        ],
        projects=[
            Project(
                id="proj1",
                name="Side Project",
                achievements=[
                    EvidenceFact(
                        id="fact_c",
                        text="Wrote Go services.",
                        skill_ids=["skill_go"],
                    )
                ],
            )
        ],
        education=[],
        certifications=[],
        languages=[],
    )


def _match(requirement_id, status, evidence_ids=()):
    from fit_cv.models import RequirementMatch

    return RequirementMatch(
        requirement_id=requirement_id,
        status=status,
        evidence_ids=list(evidence_ids),
        reason=f"{status} fixture match",
    )


def _fit(matches):
    from fit_cv.models import FitScore

    return FitScore(score=75.0, coverage=0.5, matches=matches, mandatory_gaps=[])


def _claim_dict(**overrides):
    data = {
        "text": _UNICODE_FACT_TEXT,
        "evidence_ids": ["fact_a"],
        "modified": False,
    }
    data.update(overrides)
    return data


def _cv_dict(**overrides):
    data = {
        "title": "Senior Engineer",
        "summary": "",
        "selected_claims": [_claim_dict()],
        "skill_ids": ["skill_python"],
        "selected_sections": ["experience"],
    }
    data.update(overrides)
    return data


def _audit_dict(**overrides):
    data = {
        "passed": True,
        "violations": [],
        "warnings": [],
        "evidence_coverage": 0.5,
        "review_status": "strict",
    }
    data.update(overrides)
    return data


# ---------------------------------------------------------------------------
# 1. Model strictness (spec.md §6.2 lines 315-317, 320)
# ---------------------------------------------------------------------------


def test_valid_tailored_models_construct():
    TailoredClaim, TailoredCV, AuditResult, _assemble = _new_api()

    claim = TailoredClaim(**_claim_dict())
    cv = TailoredCV(**_cv_dict())
    audit = AuditResult(**_audit_dict())

    assert isinstance(claim, TailoredClaim)
    assert claim.text == _UNICODE_FACT_TEXT
    assert claim.evidence_ids == ["fact_a"]
    assert claim.modified is False
    assert isinstance(cv, TailoredCV)
    assert cv.title == "Senior Engineer"
    assert cv.summary == ""
    assert cv.selected_claims == [claim]
    assert cv.skill_ids == ["skill_python"]
    assert cv.selected_sections == ["experience"]
    assert isinstance(audit, AuditResult)
    assert audit.passed is True
    assert audit.violations == []
    assert audit.warnings == []
    assert audit.evidence_coverage == 0.5
    assert audit.review_status == "strict"


def test_extra_fields_refused_on_all_three_models():
    TailoredClaim, TailoredCV, AuditResult, _assemble = _new_api()

    with pytest.raises(ValidationError):
        TailoredClaim(**_claim_dict(unexpected_field="bogus"))
    with pytest.raises(ValidationError):
        TailoredCV(**_cv_dict(unexpected_field="bogus"))
    with pytest.raises(ValidationError):
        AuditResult(**_audit_dict(unexpected_field="bogus"))


@pytest.mark.parametrize(
    "overrides",
    [
        {"modified": "false"},
        {"evidence_ids": "fact_a"},
        {"text": 123},
    ],
)
def test_tailored_claim_strict_types_refused(overrides):
    TailoredClaim, _TailoredCV, _AuditResult, _assemble = _new_api()

    with pytest.raises(ValidationError):
        TailoredClaim(**_claim_dict(**overrides))


@pytest.mark.parametrize(
    "overrides",
    [
        {"title": 123},
        {"summary": 456},
        {"selected_claims": "not-a-list"},
        {"skill_ids": "skill_python"},
        {"selected_sections": "experience"},
    ],
)
def test_tailored_cv_strict_types_refused(overrides):
    _TailoredClaim, TailoredCV, _AuditResult, _assemble = _new_api()

    with pytest.raises(ValidationError):
        TailoredCV(**_cv_dict(**overrides))


@pytest.mark.parametrize(
    "overrides",
    [
        {"passed": "yes"},
        {"violations": "rule"},
        {"warnings": "warn"},
        {"evidence_coverage": "0.5"},
        {"review_status": 1},
    ],
)
def test_audit_result_strict_types_refused(overrides):
    _TailoredClaim, _TailoredCV, AuditResult, _assemble = _new_api()

    with pytest.raises(ValidationError):
        AuditResult(**_audit_dict(**overrides))


@pytest.mark.parametrize(
    "field",
    ["text", "evidence_ids", "modified"],
)
def test_tailored_claim_required_fields(field):
    TailoredClaim, _TailoredCV, _AuditResult, _assemble = _new_api()

    with pytest.raises(ValidationError):
        TailoredClaim(**{k: v for k, v in _claim_dict().items() if k != field})


@pytest.mark.parametrize(
    "field",
    ["title", "summary", "selected_claims", "skill_ids", "selected_sections"],
)
def test_tailored_cv_required_fields(field):
    _TailoredClaim, TailoredCV, _AuditResult, _assemble = _new_api()

    with pytest.raises(ValidationError):
        TailoredCV(**{k: v for k, v in _cv_dict().items() if k != field})


@pytest.mark.parametrize(
    "field",
    ["passed", "violations", "warnings", "evidence_coverage", "review_status"],
)
def test_audit_result_required_fields(field):
    _TailoredClaim, _TailoredCV, AuditResult, _assemble = _new_api()

    with pytest.raises(ValidationError):
        AuditResult(**{k: v for k, v in _audit_dict().items() if k != field})


@pytest.mark.parametrize("coverage", [0.0, 0.5, 1.0])
def test_audit_result_evidence_coverage_bounds_accepted(coverage):
    _TailoredClaim, _TailoredCV, AuditResult, _assemble = _new_api()

    audit = AuditResult(**_audit_dict(evidence_coverage=coverage))

    assert audit.evidence_coverage == coverage


@pytest.mark.parametrize("coverage", [-0.1, 1.5])
def test_audit_result_evidence_coverage_out_of_range_refused(coverage):
    _TailoredClaim, _TailoredCV, AuditResult, _assemble = _new_api()

    with pytest.raises(ValidationError):
        AuditResult(**_audit_dict(evidence_coverage=coverage))


def test_empty_text_claim_accepted_documented_choice():
    """House style: text fields are plain str, no min_length (recorded choice)."""
    TailoredClaim, _TailoredCV, _AuditResult, _assemble = _new_api()

    claim = TailoredClaim(text="", evidence_ids=["fact_a"], modified=False)

    assert claim.text == ""


# ---------------------------------------------------------------------------
# 2. Strict assembly acceptance (FR-05, spec.md §6.4)
# ---------------------------------------------------------------------------


def test_assemble_strict_rebuilds_claims_from_facts():
    _TailoredClaim, TailoredCV, _AuditResult, assemble_strict = _new_api()
    profile = _profile()
    fit = _fit(
        [
            _match("req_001", "matched", ["fact_a"]),
            _match("req_002", "partial", ["fact_b"]),
        ]
    )

    cv = assemble_strict(profile, fit)

    assert isinstance(cv, TailoredCV)
    assert len(cv.selected_claims) == 2
    by_id = {claim.evidence_ids[0]: claim for claim in cv.selected_claims}
    assert set(by_id) == {"fact_a", "fact_b"}
    for claim in cv.selected_claims:
        assert len(claim.evidence_ids) == 1
        assert claim.modified is False
    assert by_id["fact_a"].text == _UNICODE_FACT_TEXT, (
        "claim text must equal the source fact text character-for-character"
    )
    assert by_id["fact_a"].evidence_ids == ["fact_a"]
    assert by_id["fact_b"].text == "Built SQL pipelines with Python."
    assert by_id["fact_b"].evidence_ids == ["fact_b"]


# ---------------------------------------------------------------------------
# 3. Selection: only matched|partial evidence ids, deduped
# ---------------------------------------------------------------------------


def test_selection_includes_matched_and_partial_only():
    _TailoredClaim, _TailoredCV, _AuditResult, assemble_strict = _new_api()
    profile = _profile()
    fit = _fit(
        [
            _match("req_001", "matched", ["fact_a"]),
            _match("req_002", "partial", ["fact_b"]),
            _match("req_003", "unknown", []),
            _match("req_004", "unmet", []),
        ]
    )

    cv = assemble_strict(profile, fit)

    assert [c.evidence_ids for c in cv.selected_claims] == [
        ["fact_a"],
        ["fact_b"],
    ]


def test_unknown_and_unmet_matches_with_evidence_ids_contribute_nothing():
    _TailoredClaim, _TailoredCV, _AuditResult, assemble_strict = _new_api()
    profile = _profile()
    fit = _fit(
        [
            _match("req_001", "matched", ["fact_a"]),
            _match("req_002", "unknown", ["fact_c"]),
            _match("req_003", "unmet", ["fact_c"]),
        ]
    )

    cv = assemble_strict(profile, fit)

    assert [c.evidence_ids for c in cv.selected_claims] == [["fact_a"]]


def test_fact_in_matched_and_partial_yields_one_claim():
    _TailoredClaim, _TailoredCV, _AuditResult, assemble_strict = _new_api()
    profile = _profile()
    fit = _fit(
        [
            _match("req_001", "matched", ["fact_a", "fact_a"]),
            _match("req_002", "partial", ["fact_a"]),
        ]
    )

    cv = assemble_strict(profile, fit)

    assert len(cv.selected_claims) == 1
    assert cv.selected_claims[0].evidence_ids == ["fact_a"]


# ---------------------------------------------------------------------------
# 4. Order equals rank_evidence order filtered to selected facts
# ---------------------------------------------------------------------------


def test_claim_order_follows_rank_evidence_not_profile_order():
    from fit_cv.matching import rank_evidence

    _TailoredClaim, _TailoredCV, _AuditResult, assemble_strict = _new_api()
    profile = _profile()
    # fact_b is supported by two matched requirements, fact_a by one:
    # ranking puts fact_b before fact_a despite profile order (a then b).
    fit = _fit(
        [
            _match("req_001", "matched", ["fact_a"]),
            _match("req_002", "matched", ["fact_b"]),
            _match("req_003", "matched", ["fact_b"]),
        ]
    )

    cv = assemble_strict(profile, fit)

    sequence = [claim.evidence_ids[0] for claim in cv.selected_claims]
    selected = {"fact_a", "fact_b"}
    assert sequence == ["fact_b", "fact_a"]
    assert sequence == [
        fact_id for fact_id in rank_evidence(profile, fit) if fact_id in selected
    ]


# ---------------------------------------------------------------------------
# 5. skill_ids: union of selected facts' skill_ids, profile order, deduped
# ---------------------------------------------------------------------------


def test_skill_ids_deduped_in_profile_order():
    _TailoredClaim, _TailoredCV, _AuditResult, assemble_strict = _new_api()
    profile = _profile()
    fit = _fit(
        [
            _match("req_001", "matched", ["fact_a"]),
            _match("req_002", "matched", ["fact_b"]),
        ]
    )

    cv = assemble_strict(profile, fit)

    # fact_b lists skill_sql before skill_python; profile order puts python first.
    assert cv.skill_ids == ["skill_python", "skill_sql"]
    profile_skill_ids = {skill.id for skill in profile.skills}
    assert all(skill_id in profile_skill_ids for skill_id in cv.skill_ids)


def test_single_fact_skill_ids_follow_profile_order_not_fact_order():
    _TailoredClaim, _TailoredCV, _AuditResult, assemble_strict = _new_api()
    profile = _profile()
    fit = _fit([_match("req_001", "matched", ["fact_b"])])

    cv = assemble_strict(profile, fit)

    assert cv.skill_ids == ["skill_python", "skill_sql"]


# ---------------------------------------------------------------------------
# 6. title / summary (Q-03 omit summary)
# ---------------------------------------------------------------------------


def test_title_and_summary_in_strict_mode():
    _TailoredClaim, _TailoredCV, _AuditResult, assemble_strict = _new_api()
    profile = _profile()
    fit = _fit([_match("req_001", "matched", ["fact_a"])])

    cv = assemble_strict(profile, fit)

    assert cv.title == "Senior Engineer"
    assert cv.summary == ""


def test_empty_professional_titles_yields_empty_title():
    _TailoredClaim, _TailoredCV, _AuditResult, assemble_strict = _new_api()
    profile = _profile(titles=())
    fit = _fit([_match("req_001", "matched", ["fact_a"])])

    cv = assemble_strict(profile, fit)

    assert cv.title == ""


# ---------------------------------------------------------------------------
# 7. selected_sections: fixed order experience -> projects
# ---------------------------------------------------------------------------


def test_selected_sections_experience_only():
    _TailoredClaim, _TailoredCV, _AuditResult, assemble_strict = _new_api()
    profile = _profile()
    fit = _fit([_match("req_001", "matched", ["fact_a"])])

    cv = assemble_strict(profile, fit)

    assert cv.selected_sections == ["experience"]


def test_selected_sections_experience_and_projects():
    _TailoredClaim, _TailoredCV, _AuditResult, assemble_strict = _new_api()
    profile = _profile()
    fit = _fit(
        [
            _match("req_001", "matched", ["fact_c"]),
            _match("req_002", "matched", ["fact_a"]),
        ]
    )

    cv = assemble_strict(profile, fit)

    assert cv.selected_sections == ["experience", "projects"]


def test_selected_sections_projects_only():
    _TailoredClaim, _TailoredCV, _AuditResult, assemble_strict = _new_api()
    profile = _profile()
    fit = _fit([_match("req_001", "matched", ["fact_c"])])

    cv = assemble_strict(profile, fit)

    assert cv.selected_sections == ["projects"]


# ---------------------------------------------------------------------------
# 8. Immutability and determinism
# ---------------------------------------------------------------------------


def test_assemble_strict_does_not_mutate_profile_and_is_deterministic():
    _TailoredClaim, _TailoredCV, _AuditResult, assemble_strict = _new_api()
    profile = _profile()
    fit = _fit(
        [
            _match("req_001", "matched", ["fact_a"]),
            _match("req_002", "partial", ["fact_b", "fact_c"]),
        ]
    )
    before = profile.model_dump()

    first = assemble_strict(profile, fit)
    second = assemble_strict(profile, fit)

    assert profile.model_dump() == before
    assert first == second


# ---------------------------------------------------------------------------
# 9. Empty selection
# ---------------------------------------------------------------------------


def test_empty_selection_all_unknown():
    _TailoredClaim, _TailoredCV, _AuditResult, assemble_strict = _new_api()
    profile = _profile()
    fit = _fit(
        [
            _match("req_001", "unknown", []),
            _match("req_002", "unknown", []),
        ]
    )

    cv = assemble_strict(profile, fit)

    assert cv.selected_claims == []
    assert cv.skill_ids == []
    assert cv.selected_sections == []
    assert cv.summary == ""
    assert cv.title == "Senior Engineer"


# ---------------------------------------------------------------------------
# 10. Dangling evidence ids ignored, never crash
# ---------------------------------------------------------------------------


def test_dangling_evidence_id_in_matched_match_ignored():
    _TailoredClaim, _TailoredCV, _AuditResult, assemble_strict = _new_api()
    profile = _profile()
    fit = _fit(
        [
            _match("req_001", "matched", ["fact_missing"]),
            _match("req_002", "matched", ["fact_a", "fact_also_missing"]),
        ]
    )

    cv = assemble_strict(profile, fit)

    assert [c.evidence_ids for c in cv.selected_claims] == [["fact_a"]]
    assert cv.skill_ids == ["skill_python"]
