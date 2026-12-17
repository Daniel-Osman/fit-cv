"""Deterministic matching, scoring and evidence ranking (FR-04; spec 04).

Offline and pure: no LLM, no randomness, no clock. The matcher invents no
synonyms — normalization is casefold + whitespace-collapse of both sides,
and skill matching uses profile skill names/aliases exactly as written.

Statuses (precedence unmet > matched > partial > unknown, exactly one per
requirement, in JobSpec order):
- ``unmet`` only via the named contradiction test: the description states a
  minimum years bound (``8+ years`` / ``at least 5 years`` / ``minimum 10
  years``) exceeding the profile's total experience date-span in months.
  Mere absence is never ``unmet``.
- ``matched``: a profile skill name/alias appears in the description as a
  delimited phrase and a fact references that skill.
- ``partial`` (adopted Q-01): no skill match, but a fact tag appears in the
  description as a delimited phrase — carries those fact ids and a
  tag/metadata reason. (Delimited = whole token(s): skill-significant
  punctuation is part of a token, not a delimiter; see ``_contains_phrase``.)
- ``unknown``: no deterministic support (evidence is never fabricated).

Scoring (adopted Q-02): ``CATEGORY_WEIGHTS`` is the one named constant
table. Per present category the mean status value (1.0/0.5/0.0); ``score``
is 100 × the weighted mean over PRESENT categories only (absent categories
excluded, weights proportionally redistributed). No requirements → score
and coverage are both None (unavailable, distinct from 0 — not an error).
``mandatory_gaps`` lists mandatory requirements with status unknown/unmet;
a partial mandatory requirement is not a gap. A low score is never an
error.
"""

from __future__ import annotations

import re
from collections import defaultdict

from fit_cv.models import (
    CareerProfile,
    EvidenceFact,
    FitScore,
    JobSpec,
    RequirementMatch,
)

CATEGORY_WEIGHTS = {
    "technical_skill": 40,
    "responsibility": 25,
    "experience_seniority": 20,
    "preferred_qualification": 10,
    "domain_familiarity": 5,
}

_STATUS_VALUES = {"matched": 1.0, "partial": 0.5, "unknown": 0.0, "unmet": 0.0}

_PLUS_YEARS_RE = re.compile(r"(\d+)\s*\+\s*years?", re.IGNORECASE)
_AT_LEAST_YEARS_RE = re.compile(r"(?:at least|minimum)\s+(\d+)\s*years?", re.IGNORECASE)


def _normalize(text: str) -> str:
    return " ".join(text.casefold().split())


# A token is an [a-z0-9] run with skill-significant punctuation (+ # . -)
# internal to it, plus an optional leading dot: "c++", "c#", "node.js",
# "ci-cd" and ".net" are each ONE token. Trailing sentence punctuation is
# stripped in _tokens ("," and ")" never enter a token; a final "." or "-"
# is removed), so "C++." tokenizes to "c++" and "SQL," to "sql".
_TOKEN_RE = re.compile(r"\.?[a-z0-9][a-z0-9+#.\-]*")


def _tokens(normalized_text: str) -> list[str]:
    return [token.rstrip(".-") for token in _TOKEN_RE.findall(normalized_text)]


def _contains_phrase(normalized_description: str, normalized_needle: str) -> bool:
    """True if the needle's token sequence occurs contiguously in the text.

    Both twins (skill/alias match and fact-tag overlap) use this one helper.
    Match is on whole tokens, never substrings: "sql" inside "nosql", "c"
    inside "c++"/"c#", "node" inside "node.js" and "net" inside ".net" are
    different tokens and do not count (spec.md 410: exact or explicitly
    mapped matches only). Skill-significant punctuation is part of a token,
    not a delimiter — the round-2 lookaround regex failed exactly there.
    """
    needle_tokens = _tokens(normalized_needle)
    if not needle_tokens:
        return False
    haystack_tokens = _tokens(normalized_description)
    width = len(needle_tokens)
    return any(
        haystack_tokens[i : i + width] == needle_tokens
        for i in range(len(haystack_tokens) - width + 1)
    )


def _month_index(yyyymm: str) -> int:
    year, month = yyyymm.split("-")
    return int(year) * 12 + int(month)


def _profile_facts(profile: CareerProfile) -> list[EvidenceFact]:
    """All facts in profile order: experience achievements, then projects."""
    facts: list[EvidenceFact] = []
    for experience in profile.experience:
        facts.extend(experience.achievements)
    for project in profile.projects:
        facts.extend(project.achievements)
    return facts


def _experience_span_months(profile: CareerProfile) -> int:
    """Total date-span months; open-ended roles end at the latest profile end."""
    ends = [
        experience.end_date
        for experience in profile.experience
        if experience.end_date is not None
    ]
    latest_end = max(ends, key=_month_index) if ends else None
    total = 0
    for experience in profile.experience:
        start = _month_index(experience.start_date)
        if experience.end_date is not None:
            end = _month_index(experience.end_date)
        elif latest_end is not None:
            end = _month_index(latest_end)
        else:
            end = start
        total += max(0, end - start)
    return total


def _years_bound(description: str) -> int | None:
    match = _PLUS_YEARS_RE.search(description) or _AT_LEAST_YEARS_RE.search(description)
    return int(match.group(1)) if match else None


def match_requirements(profile: CareerProfile, job_spec: JobSpec) -> FitScore:
    """Match every JobSpec requirement against *profile* and score the fit."""
    facts = _profile_facts(profile)
    span_months = _experience_span_months(profile)

    facts_by_skill: dict[str, list[str]] = defaultdict(list)
    for fact in facts:
        for skill_id in fact.skill_ids:
            facts_by_skill[skill_id].append(fact.id)

    matches: list[RequirementMatch] = []
    for requirement in job_spec.requirements:
        normalized_description = _normalize(requirement.description)

        bound_years = _years_bound(requirement.description)
        if bound_years is not None and bound_years * 12 > span_months:
            match = RequirementMatch(
                requirement_id=requirement.id,
                status="unmet",
                evidence_ids=[],
                reason=(
                    f"requirement needs at least {bound_years} years "
                    f"({bound_years * 12} months) but profile experience "
                    f"span is {span_months} months"
                ),
            )
            matches.append(match)
            continue

        matched: RequirementMatch | None = None
        for skill in profile.skills:
            names = [skill.name, *skill.aliases]
            if any(
                _contains_phrase(normalized_description, _normalize(name))
                for name in names
            ):
                evidence_ids = facts_by_skill.get(skill.id, [])
                if evidence_ids:
                    matched = RequirementMatch(
                        requirement_id=requirement.id,
                        status="matched",
                        evidence_ids=list(evidence_ids),
                        reason=f"skill {skill.name} matched profile evidence",
                    )
                    break
        if matched is not None:
            matches.append(matched)
            continue

        partial_facts: list[str] = []
        matched_tag = ""
        for fact in facts:
            for tag in fact.tags:
                if _contains_phrase(normalized_description, _normalize(tag)):
                    partial_facts.append(fact.id)
                    matched_tag = tag
                    break
        if partial_facts:
            matches.append(
                RequirementMatch(
                    requirement_id=requirement.id,
                    status="partial",
                    evidence_ids=partial_facts,
                    reason=f"tag/metadata overlap via tag {matched_tag}",
                )
            )
            continue

        matches.append(
            RequirementMatch(
                requirement_id=requirement.id,
                status="unknown",
                evidence_ids=[],
                reason="insufficient evidence in profile",
            )
        )

    if not job_spec.requirements:
        return FitScore(score=None, coverage=None, matches=[], mandatory_gaps=[])

    values_by_category: dict[str, list[float]] = defaultdict(list)
    for requirement, match in zip(job_spec.requirements, matches, strict=True):
        values_by_category[requirement.category].append(_STATUS_VALUES[match.status])
    weighted_total = 0.0
    weight_sum = 0
    for category, values in values_by_category.items():
        weight = CATEGORY_WEIGHTS[category]
        weighted_total += weight * (sum(values) / len(values))
        weight_sum += weight
    score = 100.0 * weighted_total / weight_sum

    matched_count = sum(1 for match in matches if match.status == "matched")
    partial_count = sum(1 for match in matches if match.status == "partial")
    coverage = (matched_count + 0.5 * partial_count) / len(matches)

    mandatory_gaps = [
        requirement.id
        for requirement, match in zip(job_spec.requirements, matches, strict=True)
        if requirement.priority == "mandatory" and match.status in ("unknown", "unmet")
    ]

    return FitScore(
        score=score,
        coverage=coverage,
        matches=matches,
        mandatory_gaps=mandatory_gaps,
    )


def rank_evidence(profile: CareerProfile, fit: FitScore) -> list[str]:
    """All fact ids by matched-support desc, partial-support desc, profile order."""
    facts = _profile_facts(profile)
    matched_support: dict[str, int] = defaultdict(int)
    partial_support: dict[str, int] = defaultdict(int)
    for match in fit.matches:
        if match.status == "matched":
            target = matched_support
        elif match.status == "partial":
            target = partial_support
        else:
            continue
        for fact_id in match.evidence_ids:
            target[fact_id] += 1

    profile_order = {fact.id: index for index, fact in enumerate(facts)}
    return sorted(
        (fact.id for fact in facts),
        key=lambda fact_id: (
            -matched_support.get(fact_id, 0),
            -partial_support.get(fact_id, 0),
            profile_order[fact_id],
        ),
    )
