"""Tests for fit-cv TailoredCV models + strict assembly (M3-1).

Contract: frozen spec.md §6.2 (lines 315-317, 320), §6.4, FR-05;
docs/specs/05-strict-assembly-verification.md; tasks/todo.md M3-1.
Public API under test:
    fit_cv.models.TailoredClaim, TailoredCV, AuditResult
    fit_cv.pipeline.assemble_strict(profile, fit) -> TailoredCV
"""

from __future__ import annotations

import re

import pytest
from pydantic import ValidationError

# ---------------------------------------------------------------------------
# Lazy public API + fictional fixtures
# ---------------------------------------------------------------------------

_UNICODE_FACT_TEXT = "Shipped Python API \u2014 cut p99 latency 40%"


def _new_api():
    """Import the M3-1 surface lazily so every test reports the same failure."""
    from fit_cv.models import AuditResult, TailoredClaim, TailoredCV
    from fit_cv.pipeline import assemble_strict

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


# ---------------------------------------------------------------------------
# 11. Verification engine (M3-2): deterministic rules E001-E012, coverage,
# purity. Contract: docs/specs/05-strict-assembly-verification.md, frozen
# spec.md FR-06 (lines 493-514); tasks/todo.md M3-2.
# Public API under test:
#     fit_cv.verify.verify_cv(profile, cv, *, job_spec=None,
#         cleaned_text=None, approved_evidence_ids=()) -> AuditResult
# ---------------------------------------------------------------------------


def _verify_api():
    """Import the M3-2 surface lazily so every new test reports one failure."""
    from fit_cv.verify import verify_cv

    return verify_cv


def _tailored_claim(
    text=_UNICODE_FACT_TEXT,
    evidence_ids=("fact_a",),
    modified=False,
):
    from fit_cv.models import TailoredClaim

    return TailoredClaim(
        text=text,
        evidence_ids=list(evidence_ids),
        modified=modified,
    )


def _tailored_cv(
    claims,
    *,
    title="Senior Engineer",
    summary="",
    skill_ids=("skill_python",),
    selected_sections=("experience",),
):
    from fit_cv.models import TailoredCV

    return TailoredCV(
        title=title,
        summary=summary,
        selected_claims=list(claims),
        skill_ids=list(skill_ids),
        selected_sections=list(selected_sections),
    )


def _mutated_cv(cv, **overrides):
    from fit_cv.models import TailoredCV

    data = cv.model_dump()
    data.update(overrides)
    return TailoredCV(**data)


def _valid_assembled_cv(profile):
    _, _, _, assemble_strict = _new_api()
    fit = _fit(
        [
            _match("req_001", "matched", ["fact_a"]),
            _match("req_002", "partial", ["fact_b"]),
        ]
    )
    return assemble_strict(profile, fit)


def _violations_text(audit):
    return "\n".join(audit.violations)


def _names_token(text, token):
    return re.search(rf"\b{re.escape(token)}\b", text.casefold()) is not None


def _two_employer_profile():
    from fit_cv.models import (
        CareerProfile,
        EvidenceFact,
        Experience,
        Identity,
        Skill,
    )

    return CareerProfile(
        schema_version=1,
        identity=Identity(name="Ada Example", email="ada@example.test"),
        professional_titles=["Senior Engineer"],
        skills=[Skill(id="skill_python", name="Python")],
        experience=[
            Experience(
                id="exp_a",
                role="Backend Engineer",
                company="Northwind Robotics",
                start_date="2020-01",
                end_date="2023-01",
                achievements=[
                    EvidenceFact(
                        id="fact_ev_a",
                        text="Built Python APIs.",
                        skill_ids=["skill_python"],
                    )
                ],
            ),
            Experience(
                id="exp_b",
                role="Platform Engineer",
                company="OtherCorp Ltd",
                start_date="2023-02",
                end_date="2025-01",
                achievements=[
                    EvidenceFact(
                        id="fact_ev_b",
                        text="Ran Python services.",
                        skill_ids=["skill_python"],
                    )
                ],
            ),
        ],
        projects=[],
        education=[],
        certifications=[],
        languages=[],
    )


def _metric_profile():
    from fit_cv.models import (
        CareerProfile,
        EvidenceFact,
        Experience,
        Identity,
        Skill,
    )

    return CareerProfile(
        schema_version=1,
        identity=Identity(name="Ada Example", email="ada@example.test"),
        professional_titles=["Senior Engineer"],
        skills=[Skill(id="skill_python", name="Python")],
        experience=[
            Experience(
                id="exp_metric",
                role="Backend Engineer",
                company="Acme Analytics",
                start_date="2020-01",
                end_date="2023-01",
                achievements=[
                    EvidenceFact(
                        id="fact_rest",
                        text="Built 3 REST APIs using FastAPI.",
                        skill_ids=["skill_python"],
                    )
                ],
            )
        ],
        projects=[],
        education=[],
        certifications=[],
        languages=[],
    )


def _job_spec(quote="Strong Python development skills"):
    from fit_cv.models import JobRequirement, JobSpec

    return JobSpec(
        title="Backend Developer",
        company="Northwind Robotics",
        requirements=[
            JobRequirement(
                id="req_001",
                description="Python development",
                category="technical_skill",
                priority="required",
                source_quote=quote,
            )
        ],
        source_hash="a" * 64,
    )


def test_verify_valid_strict_cv_passes():
    verify_cv = _verify_api()
    profile = _profile()
    cv = _valid_assembled_cv(profile)
    profile_before = profile.model_dump()
    cv_before = cv.model_dump()

    audit = verify_cv(profile, cv)

    assert audit.passed is True
    assert audit.violations == []
    assert audit.evidence_coverage == 1.0
    assert audit.review_status == "verified"
    assert audit.warnings == []
    assert profile.model_dump() == profile_before
    assert cv.model_dump() == cv_before


def test_verify_t09_unsupported_skill_rejected_e002():
    verify_cv = _verify_api()
    profile = _profile()
    cv = _valid_assembled_cv(profile)
    mutated = _mutated_cv(cv, skill_ids=[*cv.skill_ids, "skill_bogus"])

    audit = verify_cv(profile, mutated)

    assert audit.passed is False
    assert "E002:" in _violations_text(audit)
    assert audit.review_status == "failed"


def test_verify_t10_modified_metric_rejected_e003():
    verify_cv = _verify_api()
    profile = _metric_profile()
    cv = _tailored_cv(
        [
            _tailored_claim(
                text="Built 30 REST APIs using FastAPI.",
                evidence_ids=("fact_rest",),
                modified=True,
            )
        ]
    )

    audit = verify_cv(
        profile,
        cv,
        approved_evidence_ids=("fact_rest",),
    )

    text = _violations_text(audit)
    assert audit.passed is False
    assert "E003:" in text
    assert "E010:" not in text


def test_verify_t11_fabricated_evidence_id_rejected_e001():
    verify_cv = _verify_api()
    profile = _profile()
    cv = _tailored_cv(
        [
            _tailored_claim(
                text=_UNICODE_FACT_TEXT,
                evidence_ids=("fact_bogus",),
                modified=False,
            )
        ]
    )

    audit = verify_cv(profile, cv)

    assert audit.passed is False
    assert "E001:" in _violations_text(audit)


def test_verify_t11_empty_evidence_ids_rejected_e001():
    verify_cv = _verify_api()
    profile = _profile()
    cv = _tailored_cv(
        [
            _tailored_claim(
                text=_UNICODE_FACT_TEXT,
                evidence_ids=(),
                modified=False,
            )
        ]
    )

    audit = verify_cv(profile, cv)

    assert audit.passed is False
    assert "E001:" in _violations_text(audit)


def test_verify_t12_modified_title_rejected_e006():
    verify_cv = _verify_api()
    profile = _profile()
    cv = _mutated_cv(_valid_assembled_cv(profile), title="Chief Wizard")

    audit = verify_cv(profile, cv)

    assert audit.passed is False
    assert "E006:" in _violations_text(audit)


def test_verify_e004_claim_naming_different_profile_employer_rejected():
    verify_cv = _verify_api()
    profile = _two_employer_profile()
    cv = _tailored_cv(
        [
            _tailored_claim(
                text="Built Python APIs at OtherCorp Ltd.",
                evidence_ids=("fact_ev_a",),
                modified=True,
            )
        ]
    )

    audit = verify_cv(
        profile,
        cv,
        approved_evidence_ids=("fact_ev_a",),
    )

    assert audit.passed is False
    assert "E004:" in _violations_text(audit)


def test_verify_e004_claim_naming_own_employer_now_rejected():
    # Superseded under Daniel's pure-containment decision (round-2i waiver
    # #8): formerly allowance positive, now rejection lock (first miss: at).
    verify_cv = _verify_api()
    profile = _two_employer_profile()
    cv = _tailored_cv(
        [
            _tailored_claim(
                text="Built Python APIs at Northwind Robotics.",
                evidence_ids=("fact_ev_a",),
                modified=True,
            )
        ]
    )

    audit = verify_cv(
        profile,
        cv,
        approved_evidence_ids=("fact_ev_a",),
    )

    text = _violations_text(audit)
    assert audit.passed is False, (
        f"own-employer claim must fail pure containment, got {audit.violations!r}"
    )
    assert "E004:" in text
    assert _names_token(text, "at"), (
        f"E004 must name the first non-embedding token 'at', got {audit.violations!r}"
    )


def test_verify_e005_claim_with_changed_date_rejected():
    verify_cv = _verify_api()
    profile = _profile()
    cv = _tailored_cv(
        [
            _tailored_claim(
                text=_UNICODE_FACT_TEXT + " Since 2021-07.",
                evidence_ids=("fact_a",),
                modified=True,
            )
        ]
    )

    audit = verify_cv(
        profile,
        cv,
        approved_evidence_ids=("fact_a",),
    )

    assert audit.passed is False
    assert "E005:" in _violations_text(audit)


def test_verify_e007_education_section_rejected():
    verify_cv = _verify_api()
    profile = _profile()
    cv = _mutated_cv(_valid_assembled_cv(profile), selected_sections=["education"])

    audit = verify_cv(profile, cv)

    assert audit.passed is False
    assert "E007:" in _violations_text(audit)


def test_verify_t13_tampered_strict_claim_rejected_e009():
    verify_cv = _verify_api()
    profile = _profile()
    cv = _mutated_cv(
        _valid_assembled_cv(profile),
        selected_claims=[
            _tailored_claim(
                text="Delivered Python API \u2014 cut p99 latency 40%",
                evidence_ids=("fact_a",),
                modified=False,
            )
        ],
    )

    audit = verify_cv(profile, cv)

    assert audit.passed is False
    assert "E009:" in _violations_text(audit)


def test_verify_e009_unmodified_claim_with_multiple_evidence_ids_rejected():
    verify_cv = _verify_api()
    profile = _profile()
    cv = _tailored_cv(
        [
            _tailored_claim(
                text=_UNICODE_FACT_TEXT,
                evidence_ids=("fact_a", "fact_b"),
                modified=False,
            )
        ]
    )

    audit = verify_cv(profile, cv)

    assert audit.passed is False
    assert "E009:" in _violations_text(audit)


def test_verify_e010_modified_claim_without_approval_rejected():
    verify_cv = _verify_api()
    profile = _profile()
    cv = _tailored_cv(
        [
            _tailored_claim(
                text=_UNICODE_FACT_TEXT,
                evidence_ids=("fact_a",),
                modified=True,
            )
        ]
    )

    audit = verify_cv(profile, cv, approved_evidence_ids=())

    assert audit.passed is False
    assert "E010:" in _violations_text(audit)


def test_verify_e010_modified_claim_with_approval_accepted():
    verify_cv = _verify_api()
    profile = _profile()
    cv = _tailored_cv(
        [
            _tailored_claim(
                text=_UNICODE_FACT_TEXT,
                evidence_ids=("fact_a",),
                modified=True,
            )
        ]
    )

    audit = verify_cv(profile, cv, approved_evidence_ids=("fact_a",))

    assert "E010:" not in _violations_text(audit)


def test_verify_e011_broken_cv_schema_reported_not_raised():
    verify_cv = _verify_api()
    profile = _profile()
    from fit_cv.models import TailoredCV

    broken = TailoredCV.model_construct(
        title="Senior Engineer",
        summary="",
        selected_claims="junk",
        skill_ids=[],
        selected_sections=[],
    )

    audit = verify_cv(profile, broken)

    assert audit.passed is False
    assert "E011:" in _violations_text(audit)
    assert audit.evidence_coverage == 0.0


def test_verify_e012_missing_source_quote_rejected():
    verify_cv = _verify_api()
    profile = _profile()
    cv = _valid_assembled_cv(profile)

    audit = verify_cv(
        profile,
        cv,
        job_spec=_job_spec(),
        cleaned_text="We are hiring a backend developer.",
    )

    assert audit.passed is False
    assert "E012:" in _violations_text(audit)


def test_verify_e012_present_source_quote_accepted():
    verify_cv = _verify_api()
    profile = _profile()
    cv = _valid_assembled_cv(profile)

    audit = verify_cv(
        profile,
        cv,
        job_spec=_job_spec(),
        cleaned_text=(
            "We need someone with Strong Python development skills to join the team."
        ),
    )

    assert audit.passed is True
    assert "E012:" not in _violations_text(audit)


def test_verify_e012_gate_closed_when_cleaned_text_missing():
    verify_cv = _verify_api()
    profile = _profile()
    cv = _valid_assembled_cv(profile)

    audit = verify_cv(profile, cv, job_spec=_job_spec(), cleaned_text=None)

    assert audit.passed is True
    assert "E012:" not in _violations_text(audit)


def test_verify_e008_pure_and_deterministic_on_failing_path():
    verify_cv = _verify_api()
    profile = _profile()
    failing_cv = _mutated_cv(_valid_assembled_cv(profile), title="Chief Wizard")
    profile_before = profile.model_dump()
    cv_before = failing_cv.model_dump()

    first = verify_cv(profile, failing_cv)
    second = verify_cv(profile, failing_cv)

    assert first.passed is False
    assert profile.model_dump() == profile_before
    assert failing_cv.model_dump() == cv_before
    assert first == second


def test_verify_coverage_half_when_one_of_two_claims_resolves():
    verify_cv = _verify_api()
    profile = _profile()
    cv = _tailored_cv(
        [
            _tailored_claim(
                text=_UNICODE_FACT_TEXT,
                evidence_ids=("fact_a",),
                modified=False,
            ),
            _tailored_claim(
                text="Built something unsupported.",
                evidence_ids=("fact_bogus",),
                modified=False,
            ),
        ]
    )

    audit = verify_cv(profile, cv)

    assert audit.passed is False
    assert audit.evidence_coverage == 0.5


def test_verify_coverage_zero_for_empty_claims():
    verify_cv = _verify_api()
    profile = _profile()
    cv = _tailored_cv([], skill_ids=[], selected_sections=[])

    audit = verify_cv(profile, cv)

    assert audit.evidence_coverage == 0.0


# ---------------------------------------------------------------------------
# 12. M3 milestone round-2 fix: E004 invented-employer detection
# Contract: frozen spec.md:489 (assisted mode must not introduce new
# employers), :502 (E004 employer names remain unchanged).
# ---------------------------------------------------------------------------


def test_verify_e004_invented_employer_in_assisted_claim_rejected():
    verify_cv = _verify_api()
    profile = _metric_profile()
    cv = _tailored_cv(
        [
            _tailored_claim(
                text="Built 3 REST APIs using FastAPI at Juniper Observatory.",
                evidence_ids=("fact_rest",),
                modified=True,
            )
        ]
    )

    audit = verify_cv(
        profile,
        cv,
        approved_evidence_ids=("fact_rest",),
    )

    assert audit.passed is False, (
        f"invented employer must fail verification, got {audit.violations!r}"
    )
    assert "E004:" in _violations_text(audit)


def test_verify_e004_metric_preserving_claim_without_invented_org_passes():
    verify_cv = _verify_api()
    profile = _metric_profile()
    cv = _tailored_cv(
        [
            _tailored_claim(
                text="Built 3 REST APIs using FastAPI.",
                evidence_ids=("fact_rest",),
                modified=True,
            )
        ]
    )

    audit = verify_cv(
        profile,
        cv,
        approved_evidence_ids=("fact_rest",),
    )

    assert audit.passed is True
    assert "E004:" not in _violations_text(audit)


def test_verify_e004_assisted_claim_naming_own_employer_now_rejected():
    # Superseded under Daniel's pure-containment decision (round-2i waiver
    # #8): formerly allowance positive, now rejection lock (first miss: with).
    verify_cv = _verify_api()
    profile = _metric_profile()
    cv = _tailored_cv(
        [
            _tailored_claim(
                text="Built 3 REST APIs with FastAPI at Acme Analytics.",
                evidence_ids=("fact_rest",),
                modified=True,
            )
        ]
    )

    audit = verify_cv(
        profile,
        cv,
        approved_evidence_ids=("fact_rest",),
    )

    text = _violations_text(audit)
    assert audit.passed is False, (
        f"own-employer rewrite must fail pure containment, got {audit.violations!r}"
    )
    assert "E004:" in text
    assert _names_token(text, "with"), (
        f"E004 must name the first non-embedding token 'with', got {audit.violations!r}"
    )


def test_verify_e004_sentence_initial_capitalized_word_not_flagged():
    verify_cv = _verify_api()
    profile = _metric_profile()
    cv = _tailored_cv(
        [
            _tailored_claim(
                text="Built 3 REST APIs using FastAPI.",
                evidence_ids=("fact_rest",),
                modified=True,
            )
        ]
    )

    audit = verify_cv(
        profile,
        cv,
        approved_evidence_ids=("fact_rest",),
    )

    assert audit.passed is True
    assert "E004:" not in _violations_text(audit)


def test_verify_e004_pronoun_i_mid_sentence_now_rejected():
    # Superseded under Daniel's pure-containment decision (round-2i waiver
    # #8): formerly allowance positive, now rejection lock (first miss: with).
    verify_cv = _verify_api()
    profile = _metric_profile()
    cv = _tailored_cv(
        [
            _tailored_claim(
                text=("Built 3 REST APIs with FastAPI that I built at Acme Analytics."),
                evidence_ids=("fact_rest",),
                modified=True,
            )
        ]
    )

    audit = verify_cv(
        profile,
        cv,
        approved_evidence_ids=("fact_rest",),
    )

    text = _violations_text(audit)
    assert audit.passed is False, (
        f"mid-sentence pronoun claim must fail pure containment, got {audit.violations!r}"
    )
    assert "E004:" in text
    assert _names_token(text, "with"), (
        f"E004 must name the first non-embedding token 'with', got {audit.violations!r}"
    )


# ---------------------------------------------------------------------------
# 13. M3 milestone round-2b fix: case-independent E004 preposition context +
# sentence-initial capitalized-pair run.
# Contract: frozen spec.md:489 (assisted mode must not introduce new
# employers), :502 (E004 employer names remain unchanged); spec 05 rule table.
# ---------------------------------------------------------------------------


def test_verify_e004_lowercase_invented_employer_after_at_rejected():
    verify_cv = _verify_api()
    profile = _metric_profile()
    cv = _tailored_cv(
        [
            _tailored_claim(
                text="Built 3 REST APIs using FastAPI at novalume.",
                evidence_ids=("fact_rest",),
                modified=True,
            )
        ]
    )

    audit = verify_cv(
        profile,
        cv,
        approved_evidence_ids=("fact_rest",),
    )

    assert audit.passed is False, (
        f"lowercase invented employer must fail verification, got {audit.violations!r}"
    )
    assert "E004:" in _violations_text(audit)


@pytest.mark.parametrize("preposition", ["at", "for", "with", "by"])
def test_verify_e004_lowercase_invented_token_after_preposition_rejected(preposition):
    verify_cv = _verify_api()
    profile = _metric_profile()
    cv = _tailored_cv(
        [
            _tailored_claim(
                text=f"Built 3 REST APIs using FastAPI {preposition} novalume.",
                evidence_ids=("fact_rest",),
                modified=True,
            )
        ]
    )

    audit = verify_cv(
        profile,
        cv,
        approved_evidence_ids=("fact_rest",),
    )

    assert audit.passed is False, (
        f"lowercase token after {preposition!r} must fail verification, "
        f"got {audit.violations!r}"
    )
    assert "E004:" in _violations_text(audit)


def test_verify_e004_sentence_initial_preposition_casefold_detected():
    # "At" is a single sentence-initial capitalized token (exempt from the
    # capitalized check), so only a casefold preposition rule catches the
    # lowercase invented token after it.
    verify_cv = _verify_api()
    profile = _metric_profile()
    cv = _tailored_cv(
        [
            _tailored_claim(
                text="Built 3 REST APIs using FastAPI. At novalume.",
                evidence_ids=("fact_rest",),
                modified=True,
            )
        ]
    )

    audit = verify_cv(
        profile,
        cv,
        approved_evidence_ids=("fact_rest",),
    )

    assert audit.passed is False, (
        f"sentence-initial preposition must be matched casefold, "
        f"got {audit.violations!r}"
    )
    assert "E004:" in _violations_text(audit)


def test_verify_e004_possessive_lowercase_invented_token_after_at_rejected():
    verify_cv = _verify_api()
    profile = _metric_profile()
    cv = _tailored_cv(
        [
            _tailored_claim(
                text="Built 3 REST APIs using FastAPI at novalume's.",
                evidence_ids=("fact_rest",),
                modified=True,
            )
        ]
    )

    audit = verify_cv(
        profile,
        cv,
        approved_evidence_ids=("fact_rest",),
    )

    assert audit.passed is False, (
        f"possessive invented employer must fail verification, got {audit.violations!r}"
    )
    assert "E004:" in _violations_text(audit)


def test_verify_e004_sentence_initial_capitalized_run_invented_employer_rejected():
    verify_cv = _verify_api()
    profile = _metric_profile()
    cv = _tailored_cv(
        [
            _tailored_claim(
                text="Juniper Observatory built 3 REST APIs using FastAPI.",
                evidence_ids=("fact_rest",),
                modified=True,
            )
        ]
    )

    audit = verify_cv(
        profile,
        cv,
        approved_evidence_ids=("fact_rest",),
    )

    text = _violations_text(audit)
    assert audit.passed is False, (
        f"sentence-initial invented employer run must fail, got {audit.violations!r}"
    )
    assert "E004:" in text
    assert "E003:" not in text


def test_verify_e004_whitelisted_token_after_with_now_rejected():
    # Superseded under Daniel's pure-containment decision (round-2i waiver
    # #8): formerly allowance positive (Python is profile-whitelisted), now
    # rejection lock (first miss: with).
    verify_cv = _verify_api()
    profile = _metric_profile()
    cv = _tailored_cv(
        [
            _tailored_claim(
                text="Built 3 REST APIs with Python.",
                evidence_ids=("fact_rest",),
                modified=True,
            )
        ]
    )

    audit = verify_cv(
        profile,
        cv,
        approved_evidence_ids=("fact_rest",),
    )

    text = _violations_text(audit)
    assert audit.passed is False, (
        f"whitelisted token after with must fail pure containment, got {audit.violations!r}"
    )
    assert "E004:" in text
    assert _names_token(text, "with"), (
        f"E004 must name the first non-embedding token 'with', got {audit.violations!r}"
    )


def test_verify_e004_numeric_token_after_preposition_now_rejected():
    # Superseded under Daniel's pure-containment decision (round-2i waiver
    # #8): formerly allowance positive, now rejection lock (first miss: for).
    verify_cv = _verify_api()
    profile = _metric_profile()
    cv = _tailored_cv(
        [
            _tailored_claim(
                text="Built 3 REST APIs using FastAPI for 3 years.",
                evidence_ids=("fact_rest",),
                modified=True,
            )
        ]
    )

    audit = verify_cv(
        profile,
        cv,
        approved_evidence_ids=("fact_rest",),
    )

    text = _violations_text(audit)
    assert audit.passed is False, (
        f"numeric token after preposition must fail pure containment, got {audit.violations!r}"
    )
    assert "E004:" in text
    assert _names_token(text, "for"), (
        f"E004 must name the first non-embedding token 'for', got {audit.violations!r}"
    )


# ---------------------------------------------------------------------------
# 14. M3 milestone round-2c fix: E004 employment-verb context (direct-object
# "joined"/"joining" + employer). Contract: frozen spec.md:489 (assisted mode
# must not introduce new employers), :502 (E004 employer names remain
# unchanged); spec 05 rule table. Verb set pinned exactly to {joined, joining};
# token after the verb (skipping articles a/an/the, possessive 's stripped,
# casefold) is E004 unless whitelisted; generic-head exemption (closed set
# team/company/group/firm/organization/organisation) lets "Joined the team"
# pass while "Joined the vellumworks team" still flags vellumworks.
# ---------------------------------------------------------------------------


def test_verify_e004_joined_direct_object_invented_employer_rejected():
    verify_cv = _verify_api()
    profile = _metric_profile()
    cv = _tailored_cv(
        [
            _tailored_claim(
                text="Joined vellumworks and built 3 REST APIs using FastAPI.",
                evidence_ids=("fact_rest",),
                modified=True,
            )
        ]
    )

    audit = verify_cv(
        profile,
        cv,
        approved_evidence_ids=("fact_rest",),
    )

    text = _violations_text(audit)
    assert audit.passed is False, (
        "joined + invented employer direct object must fail verification, "
        f"got {audit.violations!r}"
    )
    assert "E004:" in text
    assert "E003:" not in text
    assert [claim.evidence_ids for claim in cv.selected_claims] == [["fact_rest"]]


def test_verify_e004_joining_variant_invented_employer_rejected():
    verify_cv = _verify_api()
    profile = _metric_profile()
    cv = _tailored_cv(
        [
            _tailored_claim(
                text="Built 3 REST APIs using FastAPI, joining vellumworks.",
                evidence_ids=("fact_rest",),
                modified=True,
            )
        ]
    )

    audit = verify_cv(
        profile,
        cv,
        approved_evidence_ids=("fact_rest",),
    )

    assert audit.passed is False, (
        "joining + invented employer direct object must fail verification, "
        f"got {audit.violations!r}"
    )
    assert "E004:" in _violations_text(audit)


def test_verify_e004_hired_by_invented_employer_boundary_control_rejected():
    # Regression control: "hired by X" is already covered today by the
    # preposition-context rule ("by"); must stay E004 after the verb rule lands.
    verify_cv = _verify_api()
    profile = _metric_profile()
    cv = _tailored_cv(
        [
            _tailored_claim(
                text="Built 3 REST APIs using FastAPI, hired by vellumworks.",
                evidence_ids=("fact_rest",),
                modified=True,
            )
        ]
    )

    audit = verify_cv(
        profile,
        cv,
        approved_evidence_ids=("fact_rest",),
    )

    assert audit.passed is False, (
        f"hired by + invented employer must fail verification, got {audit.violations!r}"
    )
    assert "E004:" in _violations_text(audit)


def test_verify_e004_joined_generic_head_team_now_rejected():
    # Superseded under Daniel's pure-containment decision (round-2i waiver
    # #8): formerly allowance positive, now rejection lock (first miss: with).
    verify_cv = _verify_api()
    profile = _metric_profile()
    cv = _tailored_cv(
        [
            _tailored_claim(
                text="Built 3 REST APIs using FastAPI with the team.",
                evidence_ids=("fact_rest",),
                modified=True,
            )
        ]
    )

    audit = verify_cv(
        profile,
        cv,
        approved_evidence_ids=("fact_rest",),
    )

    text = _violations_text(audit)
    assert audit.passed is False, (
        f"generic-head claim must fail pure containment, got {audit.violations!r}"
    )
    assert "E004:" in text
    assert _names_token(text, "with"), (
        f"E004 must name the first non-embedding token 'with', got {audit.violations!r}"
    )


def test_verify_e004_joined_invented_employer_modifier_before_generic_head_rejected():
    # Article + verb skip must reach "vellumworks" even though a generic head
    # ("team") follows it.
    verify_cv = _verify_api()
    profile = _metric_profile()
    cv = _tailored_cv(
        [
            _tailored_claim(
                text="Joined the vellumworks team and built 3 REST APIs using FastAPI.",
                evidence_ids=("fact_rest",),
                modified=True,
            )
        ]
    )

    audit = verify_cv(
        profile,
        cv,
        approved_evidence_ids=("fact_rest",),
    )

    assert audit.passed is False, (
        f"joined the vellumworks team must fail verification, got {audit.violations!r}"
    )
    assert "E004:" in _violations_text(audit)


def test_verify_e004_joined_own_employer_now_rejected():
    # Superseded under Daniel's pure-containment decision (round-2i waiver
    # #8): formerly allowance positive, now rejection lock (first miss: at).
    verify_cv = _verify_api()
    profile = _metric_profile()
    cv = _tailored_cv(
        [
            _tailored_claim(
                text="Built 3 REST APIs using FastAPI at Acme Analytics.",
                evidence_ids=("fact_rest",),
                modified=True,
            )
        ]
    )

    audit = verify_cv(
        profile,
        cv,
        approved_evidence_ids=("fact_rest",),
    )

    text = _violations_text(audit)
    assert audit.passed is False, (
        f"own profile employer claim must fail pure containment, got {audit.violations!r}"
    )
    assert "E004:" in text
    assert _names_token(text, "at"), (
        f"E004 must name the first non-embedding token 'at', got {audit.violations!r}"
    )


def test_verify_e004_joined_article_invented_employer_rejected():
    verify_cv = _verify_api()
    profile = _metric_profile()
    cv = _tailored_cv(
        [
            _tailored_claim(
                text="Joined a vellumworks startup and built 3 REST APIs using FastAPI.",
                evidence_ids=("fact_rest",),
                modified=True,
            )
        ]
    )

    audit = verify_cv(
        profile,
        cv,
        approved_evidence_ids=("fact_rest",),
    )

    assert audit.passed is False, (
        f"joined a vellumworks startup must fail verification, got {audit.violations!r}"
    )
    assert "E004:" in _violations_text(audit)


# ---------------------------------------------------------------------------
# 15. M3 milestone round-2d fix: E004 unified employer-context span rule.
# Contract: frozen spec.md:489 (assisted mode must not introduce new
# employers), :502 (E004 employer names remain unchanged); spec 05 rule table.
# One span rule serves trigger set {at, for, with, by, joined, joining}:
# up to 4 following tokens; articles/generics/triggers/function words {a, an,
# the, team, company, group, firm, organization, organisation, at, for, with,
# by, joined, joining, i, that} skipped inside the span; conjunction {and, or,
# but} and sentence end stop before the boundary token; numeric token stops
# the span; any other examined token must be whitelisted.
# ---------------------------------------------------------------------------


def test_verify_e004_joined_firm_invented_employer_rejected():
    verify_cv = _verify_api()
    profile = _metric_profile()
    cv = _tailored_cv(
        [
            _tailored_claim(
                text="Joined the firm sablemesh and built 3 REST APIs using FastAPI.",
                evidence_ids=("fact_rest",),
                modified=True,
            )
        ]
    )

    audit = verify_cv(
        profile,
        cv,
        approved_evidence_ids=("fact_rest",),
    )

    text = _violations_text(audit)
    assert audit.passed is False, (
        "joined the firm + invented employer inside the span must fail "
        f"verification, got {audit.violations!r}"
    )
    assert "E004:" in text
    assert "E003:" not in text


def test_verify_e004_joining_firm_invented_employer_rejected():
    verify_cv = _verify_api()
    profile = _metric_profile()
    cv = _tailored_cv(
        [
            _tailored_claim(
                text="Built 3 REST APIs using FastAPI, joining the firm sablemesh.",
                evidence_ids=("fact_rest",),
                modified=True,
            )
        ]
    )

    audit = verify_cv(
        profile,
        cv,
        approved_evidence_ids=("fact_rest",),
    )

    assert audit.passed is False, (
        "joining the firm + invented employer inside the span must fail "
        f"verification, got {audit.violations!r}"
    )
    assert "E004:" in _violations_text(audit)


def test_verify_e004_joined_team_conjunction_content_now_rejected():
    # Superseded under Daniel's universal-scan decision (round-2f, waiver #5):
    # formerly the lazy-boundary positive `..._conjunction_boundary_span_stops`
    # (conjunction stopped the round-2d span before "sablemesh"). The universal
    # scan examines every token of every resolved claim, so "sablemesh" beyond
    # the conjunction is now a rejection lock.
    verify_cv = _verify_api()
    profile = _metric_profile()
    cv = _tailored_cv(
        [
            _tailored_claim(
                text="Joined the team and sablemesh expanded rapidly using FastAPI.",
                evidence_ids=("fact_rest",),
                modified=True,
            )
        ]
    )

    audit = verify_cv(
        profile,
        cv,
        approved_evidence_ids=("fact_rest",),
    )

    text = _violations_text(audit)
    assert audit.passed is False, (
        "conjunction content naming an invented employer must fail verification, "
        f"got {audit.violations!r}"
    )
    assert "E004:" in text
    assert "sablemesh" in text.casefold()


def test_verify_e004_joined_team_sentence_end_content_now_rejected():
    # Superseded under Daniel's universal-scan decision (round-2f, waiver #5):
    # formerly the lazy-boundary positive `..._sentence_end_boundary_span_stops`
    # (sentence end stopped the round-2d span before "Sablemesh"). The
    # universal scan examines every token of every resolved claim, so
    # "Sablemesh" in the next sentence is now a rejection lock.
    verify_cv = _verify_api()
    profile = _metric_profile()
    cv = _tailored_cv(
        [
            _tailored_claim(
                text="Joined the team. Sablemesh expanded rapidly using FastAPI.",
                evidence_ids=("fact_rest",),
                modified=True,
            )
        ]
    )

    audit = verify_cv(
        profile,
        cv,
        approved_evidence_ids=("fact_rest",),
    )

    text = _violations_text(audit)
    assert audit.passed is False, (
        "sentence-end content naming an invented employer must fail verification, "
        f"got {audit.violations!r}"
    )
    assert "E004:" in text
    assert "sablemesh" in text.casefold()


def test_verify_e004_trigger_after_numeric_stop_still_flags_invented_employer():
    # "for 3" stops the span at the numeric token (existing lock
    # test_verify_e004_numeric_token_after_preposition_skips_occurrence); the
    # later "at" trigger starts its own span and still flags "novalume".
    verify_cv = _verify_api()
    profile = _metric_profile()
    cv = _tailored_cv(
        [
            _tailored_claim(
                text="Built 3 REST APIs using FastAPI for 3 years at novalume.",
                evidence_ids=("fact_rest",),
                modified=True,
            )
        ]
    )

    audit = verify_cv(
        profile,
        cv,
        approved_evidence_ids=("fact_rest",),
    )

    assert audit.passed is False, (
        f"trigger after numeric stop must still flag novalume, got {audit.violations!r}"
    )
    assert "E004:" in _violations_text(audit)


# ---------------------------------------------------------------------------
# 16. M3 milestone round-2e fix: E004 full-sentence employer-context span.
# Contract: frozen spec.md:489 (assisted mode must not introduce new
# employers), :502 (E004 employer names remain unchanged); spec 05 rule table.
# After a trigger in {at, for, with, by, joined, joining}, the span runs to
# sentence end (no token bound); numeric tokens and duration units are skipped
# and the scan continues; conjunctions {and, or, but} stop the span only when
# no content token has been examined yet (content-gated). Every examined
# content token (possessive 's stripped, casefold) must be whitelisted.
# ---------------------------------------------------------------------------


def test_verify_e004_sentence_span_flags_employer_after_numeric_token():
    verify_cv = _verify_api()
    profile = _metric_profile()
    cv = _tailored_cv(
        [
            _tailored_claim(
                text="Built 3 REST APIs using FastAPI at 3 lanternworks.",
                evidence_ids=("fact_rest",),
                modified=True,
            )
        ]
    )

    audit = verify_cv(
        profile,
        cv,
        approved_evidence_ids=("fact_rest",),
    )

    text = _violations_text(audit)
    assert audit.passed is False, (
        "invented employer after a numeric token in the sentence span must fail "
        f"verification, got {audit.violations!r}"
    )
    assert "E004:" in text
    assert "E003:" not in text


def test_verify_e004_sentence_span_flags_employer_beyond_four_tokens():
    verify_cv = _verify_api()
    profile = _metric_profile()
    cv = _tailored_cv(
        [
            _tailored_claim(
                text=(
                    "Joined the firm team company sablemesh and built 3 REST APIs "
                    "using FastAPI."
                ),
                evidence_ids=("fact_rest",),
                modified=True,
            )
        ]
    )

    audit = verify_cv(
        profile,
        cv,
        approved_evidence_ids=("fact_rest",),
    )

    text = _violations_text(audit)
    assert audit.passed is False, (
        "invented employer beyond four tokens in the sentence span must fail "
        f"verification, got {audit.violations!r}"
    )
    assert "E004:" in text
    assert "E003:" not in text


def test_verify_e004_sentence_span_continues_past_conjunction_after_content():
    verify_cv = _verify_api()
    profile = _metric_profile()
    cv = _tailored_cv(
        [
            _tailored_claim(
                text="Joined Acme and novalume and built 3 REST APIs using FastAPI.",
                evidence_ids=("fact_rest",),
                modified=True,
            )
        ]
    )

    audit = verify_cv(
        profile,
        cv,
        approved_evidence_ids=("fact_rest",),
    )

    text = _violations_text(audit)
    assert audit.passed is False, (
        "invented employer after a conjunction once content was examined must "
        f"fail verification, got {audit.violations!r}"
    )
    assert "E004:" in text
    assert "novalume" in text
    assert "E003:" not in text


def test_verify_e004_duration_and_numeric_tokens_continue_sentence_span_now_rejected():
    # Superseded under Daniel's pure-containment decision (round-2i waiver
    # #8): formerly allowance positive, now rejection lock (first miss: for).
    verify_cv = _verify_api()
    profile = _metric_profile()
    cv = _tailored_cv(
        [
            _tailored_claim(
                text="Built 3 REST APIs using FastAPI for 3 years at Acme Analytics.",
                evidence_ids=("fact_rest",),
                modified=True,
            )
        ]
    )

    audit = verify_cv(
        profile,
        cv,
        approved_evidence_ids=("fact_rest",),
    )

    text = _violations_text(audit)
    assert audit.passed is False, (
        "duration and own-employer claim must fail pure containment, "
        f"got {audit.violations!r}"
    )
    assert "E004:" in text
    assert _names_token(text, "for"), (
        f"E004 must name the first non-embedding token 'for', got {audit.violations!r}"
    )


# ---------------------------------------------------------------------------
# 17. M3 milestone round-2f fix: E004 universal token scan (Daniel approved
# B+C+D after STOP simulation). Contract: frozen spec.md:489 (assisted mode
# must not introduce new employers), :502 (E004 employer names remain
# unchanged); spec 05 rule table.
# ---------------------------------------------------------------------------


def test_verify_e004_second_sentence_invented_employer_rejected():
    # Confirmation-4 holdout variant: invented employer asserted in a second
    # sentence ("The employer was brackenforge.") must fail E004 naming it.
    verify_cv = _verify_api()
    profile = _metric_profile()
    cv = _tailored_cv(
        [
            _tailored_claim(
                text=(
                    "Built 3 REST APIs using FastAPI. The employer was brackenforge."
                ),
                evidence_ids=("fact_rest",),
                modified=True,
            )
        ]
    )

    audit = verify_cv(
        profile,
        cv,
        approved_evidence_ids=("fact_rest",),
    )

    text = _violations_text(audit)
    assert audit.passed is False, (
        "second-sentence invented employer must fail verification, "
        f"got {audit.violations!r}"
    )
    assert "E004:" in text
    assert "brackenforge" in text


def test_verify_e004_skip_set_words_whitelisted_content_now_rejected():
    # Superseded under Daniel's pure-containment decision (round-2i waiver
    # #8): formerly allowance positive, now rejection lock (first miss: with).
    verify_cv = _verify_api()
    profile = _metric_profile()
    cv = _tailored_cv(
        [
            _tailored_claim(
                text="Built 3 APIs with FastAPI and Python.",
                evidence_ids=("fact_rest",),
                modified=True,
            )
        ]
    )

    audit = verify_cv(
        profile,
        cv,
        approved_evidence_ids=("fact_rest",),
    )

    text = _violations_text(audit)
    assert audit.passed is False, (
        f"skip-set-only rewrite must fail pure containment, got {audit.violations!r}"
    )
    assert "E004:" in text
    assert _names_token(text, "with"), (
        f"E004 must name the first non-embedding token 'with', got {audit.violations!r}"
    )


# ---------------------------------------------------------------------------
# 18. M3 milestone round-2g fix: de-skip responsibility verbs from
# E004 CLAIM_VERBS. Contract: frozen spec.md:489 (assisted mode must not
# introduce new employers), :502 (E004 employer names remain unchanged);
# spec 05 rule table. `led`/`managed` leave CLAIM_VERBS; responsibility
# assertions are ordinary content tokens (whitelist-or-E004).
# ---------------------------------------------------------------------------


def test_verify_e004_managed_responsibility_invented_employer_rejected():
    # Confirmation-5 holdout: "Managed the team…" asserted supervision absent
    # from evidence; `team` is a generic-head skip, so `managed` itself must
    # be checked as content and fail E004 when not whitelisted.
    verify_cv = _verify_api()
    profile = _metric_profile()
    cv = _tailored_cv(
        [
            _tailored_claim(
                text="Managed the team that built 3 REST APIs using FastAPI.",
                evidence_ids=("fact_rest",),
                modified=True,
            )
        ]
    )

    audit = verify_cv(
        profile,
        cv,
        approved_evidence_ids=("fact_rest",),
    )

    text = _violations_text(audit)
    assert audit.passed is False, (
        f"invented responsibility verb must fail verification, got {audit.violations!r}"
    )
    assert "E004:" in text
    assert "managed" in text.casefold()
    assert "E003:" not in text


def test_verify_e004_led_responsibility_invented_employer_rejected():
    verify_cv = _verify_api()
    profile = _metric_profile()
    cv = _tailored_cv(
        [
            _tailored_claim(
                text="Led the team that built 3 REST APIs using FastAPI.",
                evidence_ids=("fact_rest",),
                modified=True,
            )
        ]
    )

    audit = verify_cv(
        profile,
        cv,
        approved_evidence_ids=("fact_rest",),
    )

    text = _violations_text(audit)
    assert audit.passed is False, (
        f"invented led responsibility must fail verification, got {audit.violations!r}"
    )
    assert "E004:" in text
    assert "led" in text.casefold()
    assert "E003:" not in text


def test_verify_e004_fact_supported_responsibility_verb_passes():
    # Fact-supported usage: the fact text itself contains "Managed", so the
    # token is whitelisted and the de-skipped verb must not fire E004.
    from fit_cv.models import (
        CareerProfile,
        EvidenceFact,
        Experience,
        Identity,
        Skill,
    )

    verify_cv = _verify_api()
    profile = CareerProfile(
        schema_version=1,
        identity=Identity(name="Ada Example", email="ada@example.test"),
        professional_titles=["Senior Engineer"],
        skills=[Skill(id="skill_python", name="Python")],
        experience=[
            Experience(
                id="exp_managed",
                role="Backend Engineer",
                company="Acme Analytics",
                start_date="2020-01",
                end_date="2023-01",
                achievements=[
                    EvidenceFact(
                        id="fact_managed",
                        text="Managed a team of 3 engineers.",
                        skill_ids=["skill_python"],
                    )
                ],
            )
        ],
        projects=[],
        education=[],
        certifications=[],
        languages=[],
    )
    cv = _tailored_cv(
        [
            _tailored_claim(
                text="Managed a team of 3 engineers.",
                evidence_ids=("fact_managed",),
                modified=True,
            )
        ]
    )

    audit = verify_cv(
        profile,
        cv,
        approved_evidence_ids=("fact_managed",),
    )

    assert audit.passed is True, (
        f"fact-supported managed usage must pass verification, got {audit.violations!r}"
    )
    assert "E004:" not in _violations_text(audit)


# ---------------------------------------------------------------------------
# 19. M3 milestone round-2h fix: E004 CLAIM_VERBS emptied (Daniel waiver #7).
# Contract: frozen spec.md:489 (assisted mode must not introduce new
# employers), :502 (E004 employer names remain unchanged); spec 05 rule
# table. Any exempt verb asserting an unperformed action must fail.
# ---------------------------------------------------------------------------


def test_verify_e004_shipped_action_verb_invented_rejected():
    # Confirmation-6 holdout: "and shipped them" asserts an unsupported
    # action; with CLAIM_VERBS emptied, `shipped` is ordinary content and
    # must fail E004 naming it (`them` remains a pronoun skip).
    verify_cv = _verify_api()
    profile = _metric_profile()
    cv = _tailored_cv(
        [
            _tailored_claim(
                text="Built 3 REST APIs using FastAPI and shipped them.",
                evidence_ids=("fact_rest",),
                modified=True,
            )
        ]
    )

    audit = verify_cv(
        profile,
        cv,
        approved_evidence_ids=("fact_rest",),
    )

    text = _violations_text(audit)
    assert audit.passed is False, (
        f"invented shipped action must fail verification, got {audit.violations!r}"
    )
    assert "E004:" in text
    assert "shipped" in text.casefold()


# ---------------------------------------------------------------------------
# 20. M3 milestone round-2i fix: E004 pure token containment (Daniel A(i),
# waiver #8). Contract: frozen spec.md:489 (assisted mode must not introduce
# new employers), :502 (E004 employer names remain unchanged); spec 05 rule
# table. A claim's token sequence must embed in order in its evidence facts.
# ---------------------------------------------------------------------------


def test_verify_e004_without_negation_invented_rejected():
    # Confirmation-7 holdout: "without FastAPI" contradicts the fact's
    # "using FastAPI"; word allowance alone must not pass a non-embedded claim.
    verify_cv = _verify_api()
    profile = _metric_profile()
    cv = _tailored_cv(
        [
            _tailored_claim(
                text="Built 3 REST APIs without FastAPI.",
                evidence_ids=("fact_rest",),
                modified=True,
            )
        ]
    )

    audit = verify_cv(
        profile,
        cv,
        approved_evidence_ids=("fact_rest",),
    )

    text = _violations_text(audit)
    assert audit.passed is False, (
        f"negated fact claim must fail containment verification, got {audit.violations!r}"
    )
    assert "E004:" in text
    assert "without" in text.casefold()


def test_verify_e004_fact_subsequence_deletion_now_rejected():
    # Superseded under Daniel's identity-or-reject decision (round-2j waiver
    # #9): deletions rejected too (confirmation-8 never-deletion holdout).
    verify_cv = _verify_api()
    profile = _metric_profile()
    cv = _tailored_cv(
        [
            _tailored_claim(
                text="Built 3 REST APIs.",
                evidence_ids=("fact_rest",),
                modified=True,
            )
        ]
    )

    audit = verify_cv(
        profile,
        cv,
        approved_evidence_ids=("fact_rest",),
    )

    text = _violations_text(audit)
    assert audit.passed is False, (
        f"deletion-only claim must fail identity verification, got {audit.violations!r}"
    )
    assert "E004:" in text
    assert _names_token(text, "fastapi"), (
        f"E004 must name the missing fact token 'fastapi', got {audit.violations!r}"
    )


# ---------------------------------------------------------------------------
# 21. M3 milestone round-2j fix: E004 identity-or-reject for modified claims
# (Daniel waiver #9). Contract: frozen spec.md:489 (assisted mode must not
# introduce new employers), :502 (E004 employer names remain unchanged);
# spec 05 rule table. Modified claim tokens must EQUAL evidence fact tokens;
# deletions rejected too.
# ---------------------------------------------------------------------------


def test_verify_e004_never_deletion_invented_rejected():
    # Confirmation-8 holdout: fact "I never built ..." vs modified claim
    # "I built ..." embeds as a subsequence today; identity-or-reject must
    # flag the missing `never`.
    from fit_cv.models import (
        CareerProfile,
        EvidenceFact,
        Experience,
        Identity,
        Skill,
    )

    verify_cv = _verify_api()
    profile = CareerProfile(
        schema_version=1,
        identity=Identity(name="Ada Example", email="ada@example.test"),
        professional_titles=["Senior Engineer"],
        skills=[Skill(id="skill_python", name="Python")],
        experience=[
            Experience(
                id="exp_never",
                role="Backend Engineer",
                company="Acme Analytics",
                start_date="2020-01",
                end_date="2023-01",
                achievements=[
                    EvidenceFact(
                        id="fact_never",
                        text="I never built 3 REST APIs using FastAPI.",
                        skill_ids=["skill_python"],
                    )
                ],
            )
        ],
        projects=[],
        education=[],
        certifications=[],
        languages=[],
    )
    cv = _tailored_cv(
        [
            _tailored_claim(
                text="I built 3 REST APIs using FastAPI.",
                evidence_ids=("fact_never",),
                modified=True,
            )
        ]
    )

    audit = verify_cv(
        profile,
        cv,
        approved_evidence_ids=("fact_never",),
    )

    text = _violations_text(audit)
    assert audit.passed is False, (
        f"never-deletion claim must fail identity verification, got {audit.violations!r}"
    )
    assert "E004:" in text
    assert _names_token(text, "never"), (
        f"E004 must name the missing fact token 'never', got {audit.violations!r}"
    )
    assert "E003:" not in text


# ---------------------------------------------------------------------------
# 22. M3 milestone round-2k fix: E004 raw-verbatim identity for modified
# claims (Daniel waiver #10). Contract: frozen spec.md:489, :999; spec 05
# rule table. A modified claim's text must equal its evidence facts' text
# verbatim after outer-whitespace strip (no case/sign/punct/numeric
# normalization); token-equal sign flips must fail E004 naming both first
# differing raw tokens.
# ---------------------------------------------------------------------------

SIGN_FACT_TEXT = "Revenue changed by -30%."
SIGN_CLAIM_TEXT = "Revenue changed by +30%."


def test_verify_e004_sign_flip_invented_rejected():
    # Confirmation-9 holdout: "-30%" fact vs "+30%" modified claim is
    # token-equal under round-2j _sequence_tokens (signs are not tokenized),
    # so raw-verbatim identity must reject it and name both differing raw
    # tokens.
    from fit_cv.models import (
        CareerProfile,
        EvidenceFact,
        Experience,
        Identity,
        Skill,
    )

    verify_cv = _verify_api()
    profile = CareerProfile(
        schema_version=1,
        identity=Identity(name="Ada Example", email="ada@example.test"),
        professional_titles=["Senior Engineer"],
        skills=[Skill(id="skill_python", name="Python")],
        experience=[
            Experience(
                id="exp_sign",
                role="Backend Engineer",
                company="Acme Analytics",
                start_date="2020-01",
                end_date="2023-01",
                achievements=[
                    EvidenceFact(
                        id="fact_sign",
                        text=SIGN_FACT_TEXT,
                        skill_ids=["skill_python"],
                    )
                ],
            )
        ],
        projects=[],
        education=[],
        certifications=[],
        languages=[],
    )
    cv = _tailored_cv(
        [
            _tailored_claim(
                text=SIGN_CLAIM_TEXT,
                evidence_ids=("fact_sign",),
                modified=True,
            )
        ]
    )

    audit = verify_cv(
        profile,
        cv,
        approved_evidence_ids=("fact_sign",),
    )

    text = _violations_text(audit)
    assert audit.passed is False, (
        f"sign-flipped claim must fail raw-verbatim verification, got {audit.violations!r}"
    )
    assert "E004:" in text
    assert "+30%." in text, (
        f"E004 must name the differing claim token '+30%.', got {audit.violations!r}"
    )
    assert "-30%." in text, (
        f"E004 must name the differing fact token '-30%.', got {audit.violations!r}"
    )
    assert "E003:" not in text


# ---------------------------------------------------------------------------
# 23. M3 milestone round-2l fix: exactly-one-evidence cardinality for modified
# claims (Daniel waiver #11). Contract: frozen spec.md:491/:777 (one original
# achievement per rewrite) + docs/specs/06-assisted-rewriting-approval.md:17.
# A modified claim must cite exactly ONE evidence entry (cited entries as
# cited; duplicates count; zero fails); len != 1 is the pinned E004
# cardinality violation regardless of resolution, and raw-verbatim equality
# applies only to the single cited fact. The pipeline twin is
# unconstructible-through-adapter: llm._RewriteItem.evidence_id is a single
# str (llm.py:239-253) and rewrite_claims builds evidence_ids=[evidence_id]
# (llm.py:341), so two-ID modified claims are unreachable through
# assemble_assisted and are locked directly against verify_cv here.
# ---------------------------------------------------------------------------


def _concat_profile():
    from fit_cv.models import (
        CareerProfile,
        EvidenceFact,
        Experience,
        Identity,
        Skill,
    )

    return CareerProfile(
        schema_version=1,
        identity=Identity(name="Ada Example", email="ada@example.test"),
        professional_titles=["Senior Engineer"],
        skills=[
            Skill(id="skill_python", name="Python"),
            Skill(id="skill_sql", name="SQL"),
        ],
        experience=[
            Experience(
                id="exp_concat",
                role="Backend Engineer",
                company="Northwind Robotics",
                start_date="2020-01",
                end_date="2023-01",
                achievements=[
                    EvidenceFact(
                        id="fact_rest",
                        text="Built 3 REST APIs using FastAPI.",
                        skill_ids=["skill_python"],
                    ),
                    EvidenceFact(
                        id="fact_sql",
                        text="Built SQL pipelines with Python.",
                        skill_ids=["skill_sql", "skill_python"],
                    ),
                ],
            )
        ],
        projects=[],
        education=[],
        certifications=[],
        languages=[],
    )


def test_verify_e004_modified_two_evidence_ids_rejected():
    # Round-2l Daniel exactly-one waiver #11 (spec.md:491/:777,
    # specs/06:17): a modified claim concatenating two achievements must be
    # rejected for citing two evidence entries, not pass verified.
    verify_cv = _verify_api()
    profile = _concat_profile()
    cv = _tailored_cv(
        [
            _tailored_claim(
                text=(
                    "Built 3 REST APIs using FastAPI. Built SQL pipelines with Python."
                ),
                evidence_ids=("fact_rest", "fact_sql"),
                modified=True,
            )
        ]
    )

    audit = verify_cv(
        profile,
        cv,
        approved_evidence_ids=("fact_rest", "fact_sql"),
    )

    text = _violations_text(audit)
    assert audit.passed is False, (
        f"two-ID modified claim must fail cardinality verification, "
        f"got {audit.violations!r}"
    )
    assert "E004:" in text
    assert "modified with 2 evidence ids" in text
    assert "exactly one required" in text
    assert "['fact_rest', 'fact_sql']" in text, (
        f"E004 must name both cited ids in list form, got {audit.violations!r}"
    )
    assert "'fact_rest'" in text
    assert "'fact_sql'" in text


def test_verify_e004_modified_verbatim_one_fact_two_ids_rejected():
    # Round-2l Daniel exactly-one waiver #11 (spec.md:491/:777,
    # specs/06:17): even when the claim text is raw-verbatim one cited fact,
    # citing two evidence ids is the pinned E004 cardinality violation (today
    # it fails raw-join invented-names instead, without the cardinality text).
    verify_cv = _verify_api()
    profile = _concat_profile()
    cv = _tailored_cv(
        [
            _tailored_claim(
                text="Built 3 REST APIs using FastAPI.",
                evidence_ids=("fact_rest", "fact_sql"),
                modified=True,
            )
        ]
    )

    audit = verify_cv(
        profile,
        cv,
        approved_evidence_ids=("fact_rest", "fact_sql"),
    )

    text = _violations_text(audit)
    assert audit.passed is False, (
        f"two-ID modified claim must fail cardinality verification, "
        f"got {audit.violations!r}"
    )
    assert "E004:" in text
    assert "modified with 2 evidence ids" in text
    assert "exactly one required" in text
    assert "['fact_rest', 'fact_sql']" in text, (
        f"E004 must name both cited ids in list form, got {audit.violations!r}"
    )
    assert "'fact_rest'" in text
    assert "'fact_sql'" in text


def test_verify_e004_modified_duplicate_evidence_id_rejected():
    # Round-2l Daniel exactly-one waiver #11 (spec.md:491/:777,
    # specs/06:17): cited entries are counted as cited, so a duplicate id
    # ('fact_rest', 'fact_rest') is two entries and fails cardinality.
    verify_cv = _verify_api()
    profile = _concat_profile()
    cv = _tailored_cv(
        [
            _tailored_claim(
                text="Built 3 REST APIs using FastAPI.",
                evidence_ids=("fact_rest", "fact_rest"),
                modified=True,
            )
        ]
    )

    audit = verify_cv(
        profile,
        cv,
        approved_evidence_ids=("fact_rest",),
    )

    text = _violations_text(audit)
    assert audit.passed is False, (
        f"duplicate-ID modified claim must fail cardinality verification, "
        f"got {audit.violations!r}"
    )
    assert "E004:" in text
    assert "modified with 2 evidence ids" in text
    assert "exactly one required" in text
    assert "['fact_rest', 'fact_rest']" in text, (
        f"E004 must name both cited entries in list form, got {audit.violations!r}"
    )
    assert "'fact_rest'" in text
