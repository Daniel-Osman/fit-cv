"""Strict assembly (FR-05; contract docs/specs/05-strict-assembly-verification.md).

Deterministic and read-only: select profile facts referenced by matched or
partial requirement matches, rebuild each claim's text directly from its
source fact (``modified=False``, spec.md §6.4), and order claims by the M2-4
evidence ranking. The summary is omitted entirely (adopted Q-03: empty,
never constructed) and no generated career claims are created. Verification
(E001–E012) is M3-2's engine, not this module.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from fit_cv import llm
from fit_cv.config import Settings
from fit_cv.ingest import ingest_source
from fit_cv.llm import extract_job_requirements
from fit_cv.matching import match_requirements, rank_evidence
from fit_cv.models import (
    AuditResult,
    CareerProfile,
    EvidenceFact,
    FitScore,
    TailoredClaim,
    TailoredCV,
)
from fit_cv.verify import verify_cv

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


# --- Assisted assembly (M3-3; FR-05 assisted half, FR-07) --------------------

FALLBACK_WARNING = (
    "assisted rewrites failed validation after corrective request; "
    "strict assembly retained"
)


class AssistedAuditError(ValueError):
    """The final audit failed (M3-4 maps this to exit 5).

    Unreachable by construction on today's paths: the post-approval audit
    re-runs the identical deterministic verification that just passed the
    candidate, and ``assemble_strict`` output always verifies clean against
    a validated profile. It exists so a future change that breaks either
    invariant fails typed instead of returning an unaudited CV.
    """


def _strict_result(
    profile: CareerProfile,
    strict_cv: TailoredCV,
    *,
    fallback: bool = False,
) -> tuple[TailoredCV, AuditResult]:
    """Return (*strict_cv*, its audit), optionally with the fallback warning."""
    audit = verify_cv(profile, strict_cv)
    if not audit.passed:
        raise AssistedAuditError("strict audit failed") from None
    if fallback:
        audit = audit.model_copy(
            update={"warnings": [*audit.warnings, FALLBACK_WARNING]}
        )
    return strict_cv, audit


def assemble_assisted(
    profile: CareerProfile,
    fit: FitScore,
    *,
    approver: Callable[[list[tuple[TailoredClaim, TailoredClaim]]], bool],
    model=None,
    settings: Settings | None = None,
) -> tuple[TailoredCV, AuditResult]:
    """Assemble strict, then propose/validate/review assisted rewrites.

    Flow (spec 06): strict assembly → rewrite proposals for the selected
    facts → deterministic validation (the candidate is validated with all
    proposed ids approved, so E003/E001/etc. — not E010 — decide) → on
    validation failure exactly ONE corrective rewrite request sharing the
    same request budget (rule-id feedback only) → strict fallback with
    ``FALLBACK_WARNING`` if still invalid (approver never called) → else
    the approver decides once on (original, proposed) pairs; declined
    keeps the strict CV (T16). Provider/budget errors from rewriting
    propagate (AiError/BudgetError) with NO fallback. Accepted output is
    re-audited and labelled ``assisted-reviewed``.
    """
    strict_cv = assemble_strict(profile, fit)
    if not strict_cv.selected_claims:
        return _strict_result(profile, strict_cv)

    facts = [(claim.evidence_ids[0], claim.text) for claim in strict_cv.selected_claims]
    budget = llm.new_request_budget(settings)

    def build_candidate(
        proposals: list[TailoredClaim],
    ) -> tuple[TailoredCV, set[str]]:
        by_id = {proposal.evidence_ids[0]: proposal for proposal in proposals}
        candidate = TailoredCV(
            title=strict_cv.title,
            summary=strict_cv.summary,
            selected_claims=[
                by_id[claim.evidence_ids[0]] for claim in strict_cv.selected_claims
            ],
            skill_ids=strict_cv.skill_ids,
            selected_sections=strict_cv.selected_sections,
        )
        return candidate, {proposal.evidence_ids[0] for proposal in proposals}

    proposals = llm.rewrite_claims(facts, model=model, settings=settings, budget=budget)
    candidate, approved_ids = build_candidate(proposals)
    audit = verify_cv(profile, candidate, approved_evidence_ids=approved_ids)
    if not audit.passed:
        rule_ids = " ".join(
            sorted({violation.split(":", 1)[0] for violation in audit.violations})
        )
        proposals = llm.rewrite_claims(
            facts,
            model=model,
            settings=settings,
            budget=budget,
            feedback=rule_ids or "validation failed",
        )
        candidate, approved_ids = build_candidate(proposals)
        audit = verify_cv(profile, candidate, approved_evidence_ids=approved_ids)
        if not audit.passed:
            return _strict_result(profile, strict_cv, fallback=True)

    by_id = {proposal.evidence_ids[0]: proposal for proposal in proposals}
    pairs = [
        (original, by_id[original.evidence_ids[0]])
        for original in strict_cv.selected_claims
    ]
    if not approver(pairs):
        return _strict_result(profile, strict_cv)

    final_audit = verify_cv(profile, candidate, approved_evidence_ids=approved_ids)
    if not final_audit.passed:
        raise AssistedAuditError("assisted final audit failed") from None
    return candidate, final_audit.model_copy(
        update={"review_status": "assisted-reviewed"}
    )


# --- Strict pipeline path (M3-4; spec.md §10 stage order) --------------------


class PipelineAuditError(ValueError):
    """The final audit failed; carries the failed ``AuditResult`` as ``.audit``.

    Raised by ``run_pipeline_strict`` INSTEAD of returning a pair, so no
    partial success is published. CLI exit-5 mapping lands with M4 wiring.
    """

    def __init__(self, audit: AuditResult):
        super().__init__("final audit failed")
        self.audit = audit


def run_pipeline_strict(
    profile: CareerProfile,
    source: str | Path,
    *,
    stdin_text: str | None = None,
    model=None,
    settings: Settings | None = None,
) -> tuple[TailoredCV, AuditResult]:
    """Run the strict pipeline end to end (internal; no rendering/artifacts).

    Stage order (spec.md §10): ingest → extract → match → strict assemble →
    verify. Error mapping (spec 08; CLI wiring is M4): ``IngestError``
    propagates unchanged (exit 3), ``AiError`` from extraction propagates
    (exit 4), ``BudgetError`` propagates (exit 7, checked before any
    additional request inside the adapter), and a failed final audit raises
    ``PipelineAuditError`` carrying the ``AuditResult`` (exit 5) with no
    partial success returned. Config errors (exit 2) are the caller's layer.
    """
    ingested = ingest_source(source, stdin_text=stdin_text)
    job_spec = extract_job_requirements(
        ingested.text,
        source_hash=ingested.source_hash,
        model=model,
        settings=settings,
    )
    fit = match_requirements(profile, job_spec)
    cv = assemble_strict(profile, fit)
    audit = verify_cv(profile, cv, job_spec=job_spec, cleaned_text=ingested.text)
    if not audit.passed:
        raise PipelineAuditError(audit)
    return cv, audit
