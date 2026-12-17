"""Tests for fit-cv profile schema + loader (M1-3; T01, T02, T03).

Contract: docs/specs/01-profile-loader.md, frozen spec.md §6.1/§6.2.
Public API under test:
    fit_cv.models.CareerProfile, fit_cv.models.EvidenceFact
    fit_cv.profile.load_profile(path) -> CareerProfile
    fit_cv.profile.ProfileError (subclass of ValueError)
"""

from __future__ import annotations

import copy
from pathlib import Path

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
FIXTURE_PATH = REPO_ROOT / "examples" / "profile.yaml"


def _api():
    """Import the locked public API lazily so every test reports the same surface."""
    from fit_cv.models import CareerProfile, EvidenceFact
    from fit_cv.profile import ProfileError, load_profile

    return CareerProfile, EvidenceFact, ProfileError, load_profile


def _load_fixture_dict() -> dict:
    with FIXTURE_PATH.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle)
    assert isinstance(data, dict), (
        "fixture examples/profile.yaml must parse to a mapping"
    )
    return data


def _write_mutated(tmp_path: Path, data: dict, name: str = "profile.yaml") -> Path:
    target = tmp_path / name
    with target.open("w", encoding="utf-8") as handle:
        yaml.safe_dump(data, handle, sort_keys=False, allow_unicode=True)
    return target


def _mutated_profile(tmp_path: Path, mutate) -> Path:
    data = copy.deepcopy(_load_fixture_dict())
    mutate(data)
    return _write_mutated(tmp_path, data)


def _first_experience_fact(data: dict) -> dict:
    for exp in data["experience"]:
        achievements = exp.get("achievements") or []
        if achievements:
            return achievements[0]
    raise AssertionError("fixture must contain at least one experience achievement")


# ---------------------------------------------------------------------------
# T01 — valid fixture loads and validates
# ---------------------------------------------------------------------------


def test_t01_valid_fixture_loads():
    CareerProfile, EvidenceFact, _ProfileError, load_profile = _api()

    assert FIXTURE_PATH.is_file(), f"fixture profile missing: {FIXTURE_PATH}"
    profile = load_profile(FIXTURE_PATH)

    assert isinstance(profile, CareerProfile)
    assert profile.schema_version == 1
    assert profile.identity.name
    assert profile.identity.email
    assert isinstance(profile.identity.links, dict)

    assert profile.skills, "fixture must define skills"
    assert profile.experience, "fixture must define experience"

    skill_ids = [skill.id for skill in profile.skills]
    assert len(skill_ids) == len(set(skill_ids)), "skill ids must be unique"
    assert all(skill.id for skill in profile.skills)

    facts = []
    for exp in profile.experience:
        assert exp.id
        assert exp.role
        assert exp.company
        assert isinstance(exp.achievements, list)
        facts.extend(exp.achievements)
    for project in profile.projects:
        assert project.id
        assert project.name
        assert isinstance(project.achievements, list)
        facts.extend(project.achievements)

    assert facts, "fixture must contain evidence facts"
    fact_ids = [fact.id for fact in facts]
    assert len(fact_ids) == len(set(fact_ids)), "evidence fact ids must be unique"

    resolved = set(skill_ids)
    for fact in facts:
        assert isinstance(fact, EvidenceFact)
        assert fact.id
        assert fact.text
        assert isinstance(fact.skill_ids, list)
        assert isinstance(fact.metrics, dict)
        assert isinstance(fact.tags, list)
        unresolved = [ref for ref in fact.skill_ids if ref not in resolved]
        assert not unresolved, (
            f"fixture fact {fact.id} has unresolved skill refs: {unresolved}"
        )

    assert profile.education, "fixture must define education"
    assert all(entry.id for entry in profile.education)
    assert isinstance(profile.certifications, list)
    assert profile.languages, "fixture must define languages"
    for language in profile.languages:
        assert language.name
        assert language.proficiency


# ---------------------------------------------------------------------------
# T02 — duplicate evidence id rejected
# ---------------------------------------------------------------------------


def test_t02_duplicate_evidence_id_within_experience_rejected(tmp_path):
    _CareerProfile, _EvidenceFact, ProfileError, load_profile = _api()

    def mutate(data: dict) -> None:
        achievements = data["experience"][0]["achievements"]
        assert achievements, "fixture experience must contain achievements"
        cloned = copy.deepcopy(achievements[0])
        achievements.append(cloned)

    path = _mutated_profile(tmp_path, mutate)
    duplicate_id = _load_fixture_dict()["experience"][0]["achievements"][0]["id"]

    with pytest.raises(ProfileError) as excinfo:
        load_profile(path)

    assert isinstance(excinfo.value, ValueError)
    assert duplicate_id in str(excinfo.value), (
        f"error message must name the duplicate evidence id {duplicate_id!r}: {excinfo.value}"
    )


def test_t02_duplicate_evidence_id_across_experience_and_project_rejected(tmp_path):
    _CareerProfile, _EvidenceFact, ProfileError, load_profile = _api()

    data = copy.deepcopy(_load_fixture_dict())
    exp_fact_id = _first_experience_fact(data)["id"]
    assert data["projects"], "fixture must contain at least one project"
    assert data["projects"][0].get("achievements"), (
        "fixture project must contain achievements"
    )

    # Copy an experience fact's id onto a project fact (different text, same id).
    data["projects"][0]["achievements"][0]["id"] = exp_fact_id
    path = _write_mutated(tmp_path, data)

    with pytest.raises(ProfileError) as excinfo:
        load_profile(path)

    assert isinstance(excinfo.value, ValueError)
    assert exp_fact_id in str(excinfo.value), (
        f"error message must name the duplicate evidence id {exp_fact_id!r}: {excinfo.value}"
    )


# ---------------------------------------------------------------------------
# T03 — unresolved skill reference rejected
# ---------------------------------------------------------------------------


def test_t03_unresolved_skill_reference_in_experience_fact_rejected(tmp_path):
    _CareerProfile, _EvidenceFact, ProfileError, load_profile = _api()
    missing_skill_id = "skill_does_not_exist_999"

    def mutate(data: dict) -> None:
        fact = _first_experience_fact(data)
        fact.setdefault("skill_ids", []).append(missing_skill_id)

    path = _mutated_profile(tmp_path, mutate)

    with pytest.raises(ProfileError) as excinfo:
        load_profile(path)

    assert isinstance(excinfo.value, ValueError)
    assert missing_skill_id in str(excinfo.value), (
        f"error message must name the unresolved skill id {missing_skill_id!r}: {excinfo.value}"
    )


def test_t03_unresolved_skill_reference_in_project_fact_rejected(tmp_path):
    _CareerProfile, _EvidenceFact, ProfileError, load_profile = _api()
    missing_skill_id = "skill_missing_project_999"

    def mutate(data: dict) -> None:
        assert data["projects"] and data["projects"][0].get("achievements")
        fact = data["projects"][0]["achievements"][0]
        fact.setdefault("skill_ids", []).append(missing_skill_id)

    path = _mutated_profile(tmp_path, mutate)

    with pytest.raises(ProfileError) as excinfo:
        load_profile(path)

    assert isinstance(excinfo.value, ValueError)
    assert missing_skill_id in str(excinfo.value), (
        f"error message must name the unresolved skill id {missing_skill_id!r}: {excinfo.value}"
    )


# ---------------------------------------------------------------------------
# Frozen-rule cases (mutated fixture dicts; never touch the fixture itself)
# ---------------------------------------------------------------------------


def test_duplicate_skill_id_rejected(tmp_path):
    _CareerProfile, _EvidenceFact, ProfileError, load_profile = _api()

    def mutate(data: dict) -> None:
        assert len(data["skills"]) >= 1
        cloned = copy.deepcopy(data["skills"][0])
        cloned["name"] = "Duplicate Skill"
        cloned["aliases"] = []
        data["skills"].append(cloned)

    duplicate_id = _load_fixture_dict()["skills"][0]["id"]
    path = _mutated_profile(tmp_path, mutate)

    with pytest.raises(ProfileError) as excinfo:
        load_profile(path)

    assert duplicate_id in str(excinfo.value), (
        f"error message must name the duplicate skill id {duplicate_id!r}: {excinfo.value}"
    )


def test_unknown_top_level_field_rejected(tmp_path):
    _CareerProfile, _EvidenceFact, ProfileError, load_profile = _api()

    def mutate(data: dict) -> None:
        data["unexpected_top_level_field"] = "bogus"

    path = _mutated_profile(tmp_path, mutate)

    with pytest.raises(ProfileError) as excinfo:
        load_profile(path)

    message = str(excinfo.value)
    assert "unexpected_top_level_field" in message, (
        f"error message must name the unknown field: {message}"
    )


def test_unknown_nested_field_in_skill_rejected(tmp_path):
    _CareerProfile, _EvidenceFact, ProfileError, load_profile = _api()

    def mutate(data: dict) -> None:
        data["skills"][0]["unexpected_skill_field"] = "bogus"

    path = _mutated_profile(tmp_path, mutate)

    with pytest.raises(ProfileError) as excinfo:
        load_profile(path)

    message = str(excinfo.value)
    assert "unexpected_skill_field" in message, (
        f"error message must name the unknown nested field: {message}"
    )


def test_unknown_nested_field_in_evidence_fact_rejected(tmp_path):
    _CareerProfile, _EvidenceFact, ProfileError, load_profile = _api()

    def mutate(data: dict) -> None:
        fact = _first_experience_fact(data)
        fact["unexpected_fact_field"] = "bogus"

    path = _mutated_profile(tmp_path, mutate)

    with pytest.raises(ProfileError) as excinfo:
        load_profile(path)

    message = str(excinfo.value)
    assert "unexpected_fact_field" in message, (
        f"error message must name the unknown nested field: {message}"
    )


def test_malformed_date_rejected(tmp_path):
    _CareerProfile, _EvidenceFact, ProfileError, load_profile = _api()

    def mutate(data: dict) -> None:
        data["experience"][0]["start_date"] = "2024-13"

    path = _mutated_profile(tmp_path, mutate)

    with pytest.raises(ProfileError) as excinfo:
        load_profile(path)

    message = str(excinfo.value)
    assert "start_date" in message or "2024-13" in message, (
        f"error message must name the offending date field or value: {message}"
    )


def test_end_date_before_start_date_rejected(tmp_path):
    _CareerProfile, _EvidenceFact, ProfileError, load_profile = _api()

    def mutate(data: dict) -> None:
        data["experience"][0]["start_date"] = "2025-06"
        data["experience"][0]["end_date"] = "2024-01"

    path = _mutated_profile(tmp_path, mutate)

    with pytest.raises(ProfileError) as excinfo:
        load_profile(path)

    message = str(excinfo.value)
    assert "end_date" in message or "start_date" in message, (
        f"error message must name the offending date field: {message}"
    )


def test_unsafe_yaml_tag_rejected(tmp_path):
    _CareerProfile, _EvidenceFact, ProfileError, load_profile = _api()

    raw = '!!python/object/apply:os.system ["echo hacked"]\n'
    target = tmp_path / "unsafe.yaml"
    target.write_text(raw, encoding="utf-8")

    with pytest.raises(ProfileError) as excinfo:
        load_profile(target)

    assert isinstance(excinfo.value, ValueError)
    assert str(excinfo.value).strip(), "ProfileError must carry a non-empty message"


@pytest.mark.parametrize("field", ["identity", "skills"])
def test_missing_required_top_level_field_rejected(tmp_path, field):
    _CareerProfile, _EvidenceFact, ProfileError, load_profile = _api()

    def mutate(data: dict) -> None:
        del data[field]

    path = _mutated_profile(tmp_path, mutate)

    with pytest.raises(ProfileError) as excinfo:
        load_profile(path)

    message = str(excinfo.value)
    assert field in message, (
        f"error message must name the missing field {field!r}: {message}"
    )


def test_nonexistent_file_raises_profile_error(tmp_path):
    _CareerProfile, _EvidenceFact, ProfileError, load_profile = _api()

    missing = tmp_path / "does_not_exist.yaml"
    assert not missing.exists()

    with pytest.raises(ProfileError) as excinfo:
        load_profile(missing)

    assert isinstance(excinfo.value, ValueError)
    assert "does_not_exist.yaml" in str(excinfo.value), (
        f"ProfileError must name the missing file path: {excinfo.value}"
    )
