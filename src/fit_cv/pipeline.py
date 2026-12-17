"""Strict assembly (FR-05; contract docs/specs/05-strict-assembly-verification.md).

Deterministic and read-only: select profile facts referenced by matched or
partial requirement matches, rebuild each claim's text directly from its
source fact (``modified=False``, spec.md §6.4), and order claims by the M2-4
evidence ranking. The summary is omitted entirely (adopted Q-03: empty,
never constructed) and no generated career claims are created. Verification
(E001–E012) is M3-2's engine, not this module.
"""

from __future__ import annotations

from fit_cv.matching import rank_evidence
from fit_cv.models import (
    CareerProfile,
    EvidenceFact,
    FitScore,
    TailoredClaim,
    TailoredCV,
)

_SECTION_ORDER = ("experience", "projects")


def assemble_strict(profile: CareerProfile, fit: FitScore) -> TailoredCV:
    """Assemble a strict TailoredCV from *profile* facts selected by *fit*.

    Selection: facts referenced by matches with status matched or partial
    only (unknown/unmet matches contribute nothing, even if hand-built with
    evidence ids); dangling ids not in the profile are ignored. Order
    follows ``rank_evidence``. The profile is never mutated.
    """
    facts_by_id: dict[str, EvidenceFact] = {}
    section_by_fact_id: dict[str, str] = {}
    for experience in profile.experience:
        for fact in experience.achievements:
            facts_by_id[fact.id] = fact
            section_by_fact_id[fact.id] = "experience"
    for project in profile.projects:
        for fact in project.achievements:
            facts_by_id[fact.id] = fact
            section_by_fact_id[fact.id] = "projects"

    selected_ids = {
        evidence_id
        for match in fit.matches
        if match.status in ("matched", "partial")
        for evidence_id in match.evidence_ids
    }

    claims: list[TailoredClaim] = []
    selected_facts: list[EvidenceFact] = []
    for fact_id in rank_evidence(profile, fit):
        if fact_id not in selected_ids:
            continue
        fact = facts_by_id[fact_id]
        selected_facts.append(fact)
        claims.append(
            TailoredClaim(text=fact.text, evidence_ids=[fact.id], modified=False)
        )

    used_skill_ids = {
        skill_id for fact in selected_facts for skill_id in fact.skill_ids
    }
    skill_ids = [skill.id for skill in profile.skills if skill.id in used_skill_ids]

    used_sections = {section_by_fact_id[fact.id] for fact in selected_facts}
    selected_sections = [
        section for section in _SECTION_ORDER if section in used_sections
    ]

    title = profile.professional_titles[0] if profile.professional_titles else ""
    return TailoredCV(
        title=title,
        summary="",
        selected_claims=claims,
        skill_ids=skill_ids,
        selected_sections=selected_sections,
    )
