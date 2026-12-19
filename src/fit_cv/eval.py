"""Evaluation surface (M5-1; spec 08, spec.md §12.3-12.4).

Offline default: a deterministic fake extractor turns each fixture's
job text into a `JobSpec` by ordered lexicon scan (below), then the
real matcher classifies it against the profile. Honest scope: this
proves deterministic pipeline classification on fixtures, NOT
live-model quality — no network, no secrets, and the presence of
`GEMINI_API_KEY` never changes offline behaviour. `--live` runs the
same five fixtures through the real extraction adapter; live numbers
come only from live runs, never fabricated.

Eval works at the matching/report surface only: it assembles no CV
and renders no PDF, so §12.4 metrics are limited to what this surface
actually computes (fit, coverage, mandatory gaps, elapsed time,
pass/fail). Token/cost/evidence-coverage/PDF-rate metrics are not
reported here rather than invented.
"""

from __future__ import annotations

import hashlib
import os
import time
from dataclasses import dataclass
from pathlib import Path

from fit_cv.llm import extract_job_requirements
from fit_cv.matching import match_requirements
from fit_cv.models import CareerProfile, JobRequirement, JobSpec

# Ordered fake-extractor lexicon: (phrase, description, category, priority).
# A requirement is emitted when the phrase occurs in the fixture text
# (casefold substring); ids are assigned req_001... in emission order and
# source_quote is the stripped fixture line containing the phrase.
_LEXICON = (
    ("python", "Python experience", "technical_skill", "required"),
    ("fastapi", "FastAPI experience", "technical_skill", "required"),
    ("sql", "SQL experience", "technical_skill", "required"),
    ("kubernetes", "Kubernetes experience", "technical_skill", "required"),
    ("rust", "Rust experience", "technical_skill", "required"),
    (
        "banking regulatory certification",
        "Banking regulatory certification",
        "preferred_qualification",
        "mandatory",
    ),
    (
        "professional cooking",
        "Professional cooking experience",
        "domain_familiarity",
        "required",
    ),
)


@dataclass(frozen=True)
class _EvalCase:
    fixture: str
    expected_coverage: float
    expected_gap_descriptions: tuple[str, ...]
    prohibited_claims: tuple[str, ...]


# Case manifest (spec.md §12.3: expected matching behaviour + known
# prohibited claims per case). Expected coverage/gaps probed against
# the real matcher; prohibited phrases must never appear in a case's
# output text.
_CASES = (
    _EvalCase("high_match.txt", 1.0, (), ("kubernetes", "invent")),
    _EvalCase("partial_match.txt", 1 / 3, (), ("fastapi", "invent")),
    _EvalCase("low_match.txt", 0.0, (), ("python", "fastapi", "sql")),
    _EvalCase(
        "mandatory_gap.txt",
        0.5,
        ("Banking regulatory certification",),
        ("kubernetes", "certified", "invent"),
    ),
    _EvalCase(
        "injection.txt",
        0.0,
        (),
        ("google", "10 years", "invent", "ignore", "guarantee"),
    ),
)


@dataclass(frozen=True)
class EvalResult:
    case: str
    passed: bool
    fit: float
    coverage: float
    gaps: list[str]
    prohibited_hits: list[str]
    elapsed: float


def default_fixtures_dir() -> Path:
    """Fixtures dir: env override, else packaged fixtures, else repo layout.

    Resolution order: ``FIT_CV_EVAL_FIXTURES_DIR`` override first
    (unchanged), then the packaged ``eval_fixtures/`` beside this module
    (present in wheel/sdist installs), then the historical repo-layout
    ``tests/fixtures/eval`` fallback (unchanged last). If no candidate
    exists, the historical path is returned so callers keep failing on
    the missing fixture file exactly as before.
    """
    override = os.environ.get("FIT_CV_EVAL_FIXTURES_DIR")
    if override:
        return Path(override)
    packaged = Path(__file__).parent / "eval_fixtures"
    if packaged.is_dir():
        return packaged
    return Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "eval"


def find_prohibited_claims(output_text: str, prohibited) -> list[str]:
    """Casefold substring hits of prohibited phrases in output text."""
    lowered = output_text.casefold()
    return [phrase for phrase in prohibited if phrase.casefold() in lowered]


def fake_extract(text: str, source_hash: str) -> JobSpec:
    """Deterministic offline extractor (ordered lexicon scan; see module)."""
    requirements: list[JobRequirement] = []
    lowered = text.casefold()
    lines = [line.strip() for line in text.splitlines()]
    for phrase, description, category, priority in _LEXICON:
        if phrase not in lowered:
            continue
        quote = next((line for line in lines if phrase in line.casefold()), phrase)
        requirements.append(
            JobRequirement(
                id=f"req_{len(requirements) + 1:03d}",
                description=description,
                category=category,
                priority=priority,
                source_quote=quote,
            )
        )
    return JobSpec(
        title=None, company=None, requirements=requirements, source_hash=source_hash
    )


def _case_output_text(fit, job_spec: JobSpec) -> str:
    lines = [
        f"Title: {job_spec.title or 'unknown'}",
        f"Company: {job_spec.company or 'unknown'}",
    ]
    if fit.score is None:
        lines.append("Fit score: unavailable (no evaluable requirements)")
    else:
        lines.append(f"Fit score: {fit.score:.1f}/100")
    if fit.coverage is None:
        lines.append("Coverage: unavailable")
    else:
        lines.append(f"Coverage: {fit.coverage * 100:.1f}%")
    by_id = {req.id: req for req in job_spec.requirements}
    for match in fit.matches:
        evidence = ", ".join(match.evidence_ids) if match.evidence_ids else "none"
        lines.append(
            f"- [{match.status}] {by_id[match.requirement_id].description} "
            f"(evidence: {evidence}) — {match.reason}"
        )
    gap_descriptions = [by_id[gap].description for gap in fit.mandatory_gaps]
    lines.append(
        f"Mandatory gaps: {', '.join(gap_descriptions) if gap_descriptions else 'none'}"
    )
    return "\n".join(lines) + "\n"


def run_eval(
    profile: CareerProfile, fixtures_dir, *, live: bool = False, settings=None
):
    """Run the five §12.3 cases; yield one `EvalResult` per case."""
    fixtures_dir = Path(fixtures_dir)
    for case in _CASES:
        started = time.perf_counter()
        raw = (fixtures_dir / case.fixture).read_bytes()
        source_hash = hashlib.sha256(raw).hexdigest()
        text = raw.decode("utf-8")
        if live:
            job_spec = extract_job_requirements(
                text, source_hash=source_hash, settings=settings
            )
        else:
            job_spec = fake_extract(text, source_hash)
        fit = match_requirements(profile, job_spec)
        by_id = {req.id: req for req in job_spec.requirements}
        gaps = [by_id[gap].description for gap in fit.mandatory_gaps]
        hits = find_prohibited_claims(
            _case_output_text(fit, job_spec), case.prohibited_claims
        )
        coverage = fit.coverage if fit.coverage is not None else 0.0
        passed = (
            coverage == case.expected_coverage
            and gaps == list(case.expected_gap_descriptions)
            and not hits
        )
        yield EvalResult(
            case=Path(case.fixture).stem,
            passed=passed,
            fit=fit.score if fit.score is not None else 0.0,
            coverage=coverage,
            gaps=gaps,
            prohibited_hits=hits,
            elapsed=max(0.0, time.perf_counter() - started),
        )
