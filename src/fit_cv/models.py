"""fit-cv data models (spec.md §6.1/§6.2; contract docs/specs/01-profile-loader.md).

Strict pydantic v2 models: unknown fields are forbidden, validation is strict
(no silent coercion — garbage types are refused, never converted quietly).
Cross-field rules (globally unique ids, resolvable skill references, sane
experience dates) live here so both direct model use and the YAML loader
enforce them identically. Error messages name the offending id/field.
"""

from __future__ import annotations

import re
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

_DATE_RE = re.compile(r"^(\d{4})-(0[1-9]|1[0-2])$")


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Identity(_Strict):
    name: str
    email: str
    phone: str | None = None
    location: str | None = None
    links: dict[str, str] = Field(default_factory=dict)


class Skill(_Strict):
    id: str
    name: str
    aliases: list[str] = Field(default_factory=list)


class EvidenceFact(_Strict):
    id: str
    text: str
    skill_ids: list[str] = Field(default_factory=list)
    metrics: dict[str, Any] = Field(default_factory=dict)
    tags: list[str] = Field(default_factory=list)


def _check_month(value: str, field: str) -> str:
    if not _DATE_RE.match(value):
        raise ValueError(
            f"{field} must be a YYYY-MM date with a real month, got {value!r}"
        )
    return value


class Experience(_Strict):
    id: str
    role: str
    company: str
    start_date: str
    end_date: str | None = None
    achievements: list[EvidenceFact] = Field(default_factory=list)

    @field_validator("start_date", "end_date", mode="after")
    @classmethod
    def _valid_month(cls, value: str | None, info) -> str | None:
        if value is None:
            return None
        return _check_month(value, info.field_name)

    @model_validator(mode="after")
    def _end_not_before_start(self) -> Experience:
        if self.end_date is not None and self.end_date < self.start_date:
            raise ValueError(
                f"experience {self.id!r}: end_date {self.end_date!r} is before "
                f"start_date {self.start_date!r}"
            )
        return self


class Project(_Strict):
    id: str
    name: str
    url: str | None = None
    achievements: list[EvidenceFact] = Field(default_factory=list)


class Education(_Strict):
    id: str
    institution: str
    qualification: str
    graduation_year: int


class Certification(_Strict):
    id: str
    name: str
    issuer: str | None = None
    year: int | None = None


class Language(_Strict):
    name: str
    proficiency: str


class CareerProfile(_Strict):
    schema_version: Literal[1]
    identity: Identity
    professional_titles: list[str] = Field(default_factory=list)
    skills: list[Skill]
    experience: list[Experience]
    projects: list[Project]
    education: list[Education]
    certifications: list[Certification]
    languages: list[Language]

    @model_validator(mode="after")
    def _unique_ids_and_resolvable_refs(self) -> CareerProfile:
        seen: dict[str, str] = {}

        def claim(entry_id: str, where: str) -> None:
            if entry_id in seen:
                raise ValueError(
                    f"duplicate id {entry_id!r} ({where}); already used for {seen[entry_id]}"
                )
            seen[entry_id] = where

        for skill in self.skills:
            claim(skill.id, "skill")
        for exp in self.experience:
            claim(exp.id, "experience")
            for fact in exp.achievements:
                claim(fact.id, f"evidence fact in experience {exp.id!r}")
        for project in self.projects:
            claim(project.id, "project")
            for fact in project.achievements:
                claim(fact.id, f"evidence fact in project {project.id!r}")
        for entry in self.education:
            claim(entry.id, "education")
        for entry in self.certifications:
            claim(entry.id, "certification")

        skill_ids = {skill.id for skill in self.skills}
        for exp in self.experience:
            for fact in exp.achievements:
                self._check_refs(fact, skill_ids)
        for project in self.projects:
            for fact in project.achievements:
                self._check_refs(fact, skill_ids)
        return self

    @staticmethod
    def _check_refs(fact: EvidenceFact, skill_ids: set[str]) -> None:
        for ref in fact.skill_ids:
            if ref not in skill_ids:
                raise ValueError(
                    f"evidence fact {fact.id!r} references unknown skill id {ref!r}"
                )


# --- JobSpec family (spec.md §6.2/§6.3, FR-04; contracts
# docs/specs/03-job-extraction.md and docs/specs/04-matching-scoring.md) ---

# Category membership: "technical_skill" is attested verbatim in the frozen
# §6.3 example; the other four are the FR-04 scoring categories snake_cased.
RequirementCategory = Literal[
    "technical_skill",
    "responsibility",
    "experience_seniority",
    "preferred_qualification",
    "domain_familiarity",
]

# "required"/"preferred" attested in §6.3; "mandatory" from §9.2 rule 3.
RequirementPriority = Literal["mandatory", "required", "preferred"]

# Requirement statuses attested in FR-04.
MatchStatus = Literal["matched", "partial", "unknown", "unmet"]


class SourceQuoteError(ValueError):
    """A requirement's source_quote does not exist in the ingested job text."""


class JobRequirement(_Strict):
    id: str
    description: str
    category: RequirementCategory
    priority: RequirementPriority
    source_quote: str

    @field_validator("source_quote", mode="after")
    @classmethod
    def _non_empty_quote(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("source_quote must be a non-empty quotation")
        return value


class JobSpec(_Strict):
    # title/company are required fields; None is the explicit unknown value
    # (never invented, never an empty-string stand-in).
    title: str | None
    company: str | None
    requirements: list[JobRequirement]
    source_hash: str


class RequirementMatch(_Strict):
    requirement_id: str
    status: MatchStatus
    evidence_ids: list[str]
    reason: str


class FitScore(_Strict):
    # score None = unavailable (no evaluable requirements), distinct from 0;
    # coverage None mirrors it when no requirements can be evaluated (M2-4
    # reconciliation of the coverage pin against the M2-2 float type).
    # Ranges per §6.2 "constrained numerical values": score on the frozen
    # 0-100 example scale, coverage as a 0-1 fraction.
    score: float | None = Field(ge=0, le=100)
    coverage: float | None = Field(default=None, ge=0, le=1)
    matches: list[RequirementMatch]
    mandatory_gaps: list[str]


def _collapse_whitespace(text: str) -> str:
    return " ".join(text.split())


def quote_in_text(quote: str, text: str) -> bool:
    """Source-quote rule: whitespace-collapsed, case-sensitive substring test."""
    collapsed_quote = _collapse_whitespace(quote)
    if not collapsed_quote:
        return False
    return collapsed_quote in _collapse_whitespace(text)


def validate_source_quotes(job_spec: JobSpec, cleaned_text: str) -> JobSpec:
    """Return *job_spec* unchanged if every quote verifies, else raise.

    Raises SourceQuoteError naming the offending requirement id(s); a
    requirement with an unverified quote never reaches matching (T06).
    """
    offending = [
        requirement.id
        for requirement in job_spec.requirements
        if not quote_in_text(requirement.source_quote, cleaned_text)
    ]
    if offending:
        raise SourceQuoteError(
            "source quote not found in job text for requirement(s): "
            + ", ".join(offending)
        )
    return job_spec


class TailoredClaim(_Strict):
    text: str
    evidence_ids: list[str]
    modified: bool


class TailoredCV(_Strict):
    title: str
    summary: str
    selected_claims: list[TailoredClaim]
    skill_ids: list[str]
    selected_sections: list[str]


class AuditResult(_Strict):
    # evidence_coverage range per §6.2 "constrained numerical values".
    passed: bool
    violations: list[str]
    warnings: list[str]
    evidence_coverage: float = Field(ge=0, le=1)
    review_status: str


class RunReport(_Strict):
    # M4-3 addition: frozen §6.2 names these fields without types; the
    # shapes here are the recorded builder pin (spec 08 reporting):
    # duration is wall-clock seconds, usage counts pipeline-stage model
    # invocations ({"requests": n}), estimated_cost is USD from the
    # closed flat per-mode estimates (a guard, not a billing guarantee).
    run_id: str
    status: str
    model: str
    duration: float = Field(ge=0)
    usage: dict[str, int]
    estimated_cost: float = Field(ge=0)
