"""Strict assembly (FR-05; contract docs/specs/05-strict-assembly-verification.md).

Deterministic and read-only: select profile facts referenced by matched or
partial requirement matches, rebuild each claim's text directly from its
source fact (``modified=False``, spec.md §6.4), and order claims by the M2-4
evidence ranking. The summary is omitted entirely (adopted Q-03: empty,
never constructed) and no generated career claims are created. Verification
(E001–E012) is M3-2's engine, not this module.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import tempfile
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from fit_cv import llm
from fit_cv.config import Settings, resolve_settings
from fit_cv.ingest import ingest_source
from fit_cv.llm import extract_job_requirements
from fit_cv.matching import match_requirements, rank_evidence
from fit_cv.models import (
    AuditResult,
    CareerProfile,
    EvidenceFact,
    FitScore,
    RunReport,
    TailoredClaim,
    TailoredCV,
)
from fit_cv.profile import ProfileError, load_profile
from fit_cv.render import (
    PdfVerificationError,
    build_resume_data,
    render_audited_resume,
    verify_resume_pdf,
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


# --- Apply pipeline + run artifacts + verify (M4-3; spec 08, FR-10) ----------

# Closed flat cost estimates (spec 08): strict 0.004 / assisted 0.009 USD.
# Price table behind them: gemini-3.5-flash-lite 0.30 in / 2.50 out per 1M
# tokens; gemini-3.8-flash 0.75/3.75 to 2026-12-31, then 1.50/7.50. The
# adapter exposes no token counts (M2-3 counts-only budget), so the flat
# closed estimates govern run.json for every model string (recorded):
# estimates are guards, not billing guarantees.
_ESTIMATED_COST = {"strict": 0.004, "assisted": 0.009}
_RUN_ARTIFACTS = (
    "resume.pdf",
    "resume.json",
    "fit-report.md",
    "audit.json",
    "run.json",
    "job.json",
)


class RunDirError(ValueError):
    """Run directory missing, incomplete, or unparseable (CLI exit 2)."""


class RunHashMismatchError(ValueError):
    """Stored hashes do not recompute (edited sources/artifacts; exit 5)."""


@dataclass(frozen=True)
class ApplyResult:
    run_dir: Path
    report: RunReport
    audit: AuditResult
    fit: FitScore


def _sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _run_slug(title: str | None) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", (title or "").casefold()).strip("-")[:40]
    return slug or "job"


def _run_id(title: str | None, profile_hash: str, source_hash: str) -> str:
    hash8 = _sha256_hex(f"{profile_hash}:{source_hash}".encode())[:8]
    return f"{_run_slug(title)}-{hash8}"


def _write_json(path: Path, payload: Any) -> None:
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def _fit_report_markdown(fit: FitScore, job_spec: Any) -> str:
    lines = [
        "# Fit report",
        "",
        f"Title: {job_spec.title or 'unknown'}",
        f"Company: {job_spec.company or 'unknown'}",
        "",
    ]
    if fit.score is None:
        lines.append("Fit score: unavailable (no evaluable requirements)")
    else:
        lines.append(f"Fit score: {fit.score:.1f}/100 (documented coverage)")
    if fit.coverage is None:
        lines.append("Coverage: unavailable")
    else:
        lines.append(f"Coverage: {fit.coverage * 100:.1f}%")
    lines.append("")
    requirements_by_id = {req.id: req for req in job_spec.requirements}
    for match in fit.matches:
        description = requirements_by_id[match.requirement_id].description
        evidence = ", ".join(match.evidence_ids) if match.evidence_ids else "none"
        lines.append(
            f"- [{match.status}] {description} (evidence: {evidence}) — {match.reason}"
        )
    gaps = ", ".join(fit.mandatory_gaps) if fit.mandatory_gaps else "none"
    lines.append(f"Mandatory gaps: {gaps}")
    return "\n".join(lines) + "\n"


def run_apply(
    profile: CareerProfile,
    source: str | Path,
    *,
    mode: str = "strict",
    approver: Callable[[list[tuple[TailoredClaim, TailoredClaim]]], bool] | None = None,
    model=None,
    settings: Settings | None = None,
    stdin_text: str | None = None,
    output_dir: str | Path | None = None,
    profile_path: str | Path | None = None,
) -> ApplyResult:
    """Run the full apply pipeline and publish one isolated run directory.

    Stage order (spec.md §10): ingest → extract → match → strict/assisted
    assembly → final job-context audit → render to temp → FR-09 verify
    (inside rendering) → publish the six FR-10 artifacts into
    ``<output>/<slug>-<hash8>/``. Any failure publishes nothing: staging
    is removed and prior runs are untouched. Errors propagate typed for
    CLI exit mapping (spec 08): IngestError 3, AiError 4,
    PipelineAuditError/AssistedAuditError 5, render/verification errors
    6, BudgetError 7. The cost guard fires before extraction when the
    closed per-mode estimate exceeds ``settings.max_cost_usd``.
    """
    started = time.monotonic()
    if mode not in _ESTIMATED_COST:
        raise ValueError(f"unknown mode {mode!r}; expected strict or assisted")
    if mode == "assisted" and approver is None:
        raise ValueError("assisted mode requires an approver")
    estimated_cost = _ESTIMATED_COST[mode]
    if settings is not None and estimated_cost > settings.max_cost_usd:
        raise llm.BudgetError("AI request budget exhausted") from None

    ingested = ingest_source(source, stdin_text=stdin_text)
    job_spec = extract_job_requirements(
        ingested.text,
        source_hash=ingested.source_hash,
        model=model,
        settings=settings,
    )
    fit = match_requirements(profile, job_spec)
    if mode == "strict":
        final_cv = assemble_strict(profile, fit)
        audit_to_use = verify_cv(
            profile, final_cv, job_spec=job_spec, cleaned_text=ingested.text
        )
        if not audit_to_use.passed:
            raise PipelineAuditError(audit_to_use)
    else:
        final_cv, assisted_audit = assemble_assisted(
            profile, fit, approver=approver, model=model, settings=settings
        )
        approved_ids = {
            evidence_id
            for claim in final_cv.selected_claims
            if claim.modified
            for evidence_id in claim.evidence_ids
        }
        final_check = verify_cv(
            profile,
            final_cv,
            job_spec=job_spec,
            cleaned_text=ingested.text,
            approved_evidence_ids=approved_ids,
        )
        if not final_check.passed:
            raise PipelineAuditError(final_check)
        audit_to_use = assisted_audit

    output_root = (
        Path(output_dir)
        if output_dir is not None
        else (settings.output if settings is not None else Path("output"))
    )
    output_root.mkdir(parents=True, exist_ok=True)
    if profile_path is not None:
        profile_hash = _sha256_hex(Path(profile_path).read_bytes())
    else:
        profile_hash = _sha256_hex(profile.model_dump_json().encode())
    source_hash = ingested.source_hash
    run_id = _run_id(job_spec.title, profile_hash, source_hash)

    staging = Path(tempfile.mkdtemp(prefix=".fit-cv-staging-", dir=output_root))
    try:
        outcome = render_audited_resume(
            profile, final_cv, audit_to_use, staging / "resume.pdf"
        )
        dropped_ids = list(outcome.dropped_evidence_ids)
        dropped_set = set(dropped_ids)
        kept_claims = [
            claim
            for claim in final_cv.selected_claims
            if not any(eid in dropped_set for eid in claim.evidence_ids)
        ]
        kept_tailored = final_cv.model_copy(update={"selected_claims": kept_claims})
        if mode == "strict":
            requests = 1
        elif FALLBACK_WARNING in audit_to_use.warnings:
            requests = 3
        else:
            requests = 2
        report = RunReport(
            run_id=run_id,
            status=audit_to_use.review_status,
            model=settings.model if settings is not None else resolve_settings().model,
            duration=max(0.0, time.monotonic() - started),
            usage={"requests": requests},
            estimated_cost=estimated_cost,
        )
        _write_json(
            staging / "resume.json",
            {
                "resume": build_resume_data(profile, kept_tailored),
                "tailored": kept_tailored.model_dump(),
                "claims": [claim.model_dump() for claim in kept_claims],
                "dropped_evidence_ids": dropped_ids,
                "profile_hash": profile_hash,
                "source_hash": source_hash,
            },
        )
        _write_json(staging / "audit.json", outcome.audit.model_dump())
        (staging / "fit-report.md").write_text(
            _fit_report_markdown(fit, job_spec), encoding="utf-8"
        )
        _write_json(staging / "run.json", report.model_dump())
        artifact_hashes = {
            name: _sha256_hex((staging / name).read_bytes())
            for name in ("resume.pdf", "resume.json", "audit.json", "fit-report.md")
        }
        _write_json(
            staging / "job.json",
            {
                "job_spec": job_spec.model_dump(),
                "source_hash": source_hash,
                "profile_hash": profile_hash,
                "profile_path": str(profile_path) if profile_path else "",
                "artifact_hashes": artifact_hashes,
            },
        )
        run_dir = output_root / run_id
        if run_dir.exists():
            shutil.rmtree(run_dir)
        shutil.move(str(staging), str(run_dir))
    finally:
        if staging.exists():
            shutil.rmtree(staging, ignore_errors=True)
    return ApplyResult(run_dir=run_dir, report=report, audit=outcome.audit, fit=fit)


def verify_run_dir(run_dir: str | Path) -> RunReport:
    """Revalidate a published run directory; return its `RunReport`.

    Recomputes, in order: artifact presence/parseability, the recorded
    profile file's SHA-256 against ``job.json``, the run-id derivation
    (slug + hash8 from stored hashes against the directory name), the
    four recorded artifact hashes (manifest keys must equal the exact set
    `run_apply` writes), then FR-09 verification of
    ``resume.pdf`` against the profile named in ``job.json`` and the
    tailored CV stored in ``resume.json`` (dropped claims excluded).
    Raises `RunDirError`, `RunHashMismatchError`, or
    `PdfVerificationError` (CLI exits 2/5/6).
    """
    root = Path(run_dir)
    if not root.is_dir():
        raise RunDirError(f"run directory not found: {root}") from None
    missing = [name for name in _RUN_ARTIFACTS if not (root / name).is_file()]
    if missing:
        raise RunDirError(
            f"run directory {root} missing artifact(s): {', '.join(missing)}"
        )
    try:
        job = json.loads((root / "job.json").read_text(encoding="utf-8"))
        resume = json.loads((root / "resume.json").read_text(encoding="utf-8"))
        run = json.loads((root / "run.json").read_text(encoding="utf-8"))
        report = RunReport(**run)
    except (OSError, TypeError, ValueError):
        raise RunDirError(f"run directory {root} has unparseable artifacts") from None

    profile_path_value = job.get("profile_path") if isinstance(job, dict) else None
    if not profile_path_value:
        raise RunDirError("run directory records no profile path")
    profile_path = Path(profile_path_value)
    try:
        actual_profile_hash = _sha256_hex(profile_path.read_bytes())
    except OSError:
        raise RunHashMismatchError(
            "recorded profile is missing; cannot revalidate hashes"
        ) from None
    if actual_profile_hash != job.get("profile_hash"):
        raise RunHashMismatchError(
            "profile hash mismatch: profile edited since the run"
        )

    try:
        title = job["job_spec"]["title"]
        expected_run_id = _run_id(title, job["profile_hash"], job["source_hash"])
    except (KeyError, TypeError):
        raise RunDirError("run directory job.json is incomplete") from None
    if expected_run_id != root.name or report.run_id != root.name:
        raise RunHashMismatchError(
            "run id mismatch: directory contents do not recompute from hashes"
        )

    artifact_hashes = job.get("artifact_hashes")
    if not isinstance(artifact_hashes, dict):
        raise RunDirError("run directory job.json records no artifact hashes")
    # The manifest must carry exactly the digest set run_apply writes;
    # a removed digest must never vacuously pass (M4 round-2 holdout).
    required_digests = {"resume.pdf", "resume.json", "audit.json", "fit-report.md"}
    recorded_digests = set(artifact_hashes)
    if recorded_digests != required_digests:
        problems = []
        missing_digests = sorted(required_digests - recorded_digests)
        if missing_digests:
            problems.append(f"missing artifact digest(s): {', '.join(missing_digests)}")
        unexpected_digests = sorted(recorded_digests - required_digests)
        if unexpected_digests:
            problems.append(
                f"unexpected artifact digest(s): {', '.join(unexpected_digests)}"
            )
        raise RunHashMismatchError(
            "artifact hash manifest mismatch: " + "; ".join(problems)
        )
    for name, digest in artifact_hashes.items():
        if _sha256_hex((root / name).read_bytes()) != digest:
            raise RunHashMismatchError(f"artifact hash mismatch: {name}")

    try:
        profile = load_profile(profile_path)
    except ProfileError:
        raise RunDirError("recorded profile cannot be loaded") from None
    try:
        tailored = TailoredCV(**resume["tailored"])
        dropped = resume["dropped_evidence_ids"]
    except (KeyError, TypeError, ValueError):
        raise RunDirError("run directory resume.json is incomplete") from None
    verification = verify_resume_pdf(
        root / "resume.pdf", profile, tailored, dropped_evidence_ids=dropped
    )
    if not verification.passed:
        raise PdfVerificationError(
            "PDF verification failed (ATS readiness) checks: "
            + ", ".join(verification.failed_checks),
            verification=verification,
        )
    return report
