"""Deterministic verification engine (FR-06; contract spec 05, E001-E012).

Pure, offline, no LLM: ``verify_cv`` reads a profile and a TailoredCV and
returns an ``AuditResult`` — it never mutates either input and never raises
for rule violations. Violations are strings prefixed ``E0xx: ``; ``passed``
is true only when the list is empty. ``warnings`` is always empty here
(assisted-mode warnings are M3-3's surface) and ``review_status`` is
``"verified"``/``"failed"`` (assisted labels are M3-3's).

Recorded rule choices (spec 05 leaves these to the engine):
- E003 compares number tokens by value after stripping ``,``/``%``/``$``
  adornments (``1,000`` == ``1000``, ``40%`` == ``40``).
- E004's known-other-employer check is skipped for claims whose evidence is
  only project facts (projects have no employer to check against, spec 05
  rule table); the invented-proper-noun check applies to any claim with
  resolved evidence (recorded M3 round-2 extension). Round-2b extension
  (Daniel cap waiver): case-independent preposition-context detection for
  {at, for, with, by} (following token whitelisted or numeric-skip,
  possessive `'s` stripped), plus sentence-initial capitalized pairs where
  BOTH consecutive tokens are non-whitelisted — the literal "not all
  whitelisted" run rule breaks the locked `Developed SQL …` positive
  (unknown verb + whitelisted SQL), so a whitelisted second token breaks
  the pair; mixed runs like `Juniper FastAPI …` are the recorded residual.
  Round-2c extension (Daniel second cap waiver): direct-object employment
  verbs {joined, joining} — the exact pinned set (hired/works/employed
  already take by/at prepositions covered above) — flag the following token
  (articles {a, an, the} skipped; closed generic-head set {team, company,
  group, firm, organization, organisation} exempt so `Joined the team …`
  names no specific employer, while `Joined the vellumworks team …` flags).
  Round-2d extension (Daniel structural span waiver): ONE employer-context
  span replaces the round-2b preposition-only and round-2c verb+exemption
  checks — up to 4 tokens after any trigger in {at, for, with, by, joined,
  joining}; articles, generic heads, trigger tokens, and {i, that} are
  skipped inside the span (never flagged, never terminate it), while
  boundary conjunctions {and, or, but}, sentence end, and a numeric token
  stop it (numeric stop protects the locked `for 3 years` positive). The
  skip set's trigger/{i, that} entries are locked by the pre-existing
  `with FastAPI at Acme Analytics` and `… that I built …` positives.
  Residuals: employer content beyond 4 tokens, after a boundary, or after
  a numeric stop under the same trigger is unexamined.
  Round-2e extension (Daniel full-sentence span waiver #4): the span now
  runs from any trigger to SENTENCE END with no token bound and numerics
  skipped-and-continued (superseding the round-2d 4-token bound, numeric
  stop, and plain conjunction stop; closes `at 3 lanternworks`). Skip set
  gains closed duration units {year, years, month, months, week, weeks,
  day, days, hour, hours} so the locked `for 3 years` positive survives
  numeric-continue. Conjunctions {and, or, but} are content-gated: they
  stop the span only before any content token has been examined (locked
  pin `Joined the team and sablemesh …` survives; `Joined Acme and
  novalume …` flags). Residuals: invented content after a conjunction in
  a span that saw no content token yet, and content in later sentences,
  remain unexamined by this rule.
  Round-2f extension (Daniel universal-scan waiver #5): the trigger-span
  loop is superseded by a UNIVERSAL scan — every ``_WORD_RE`` token of a
  resolved-evidence claim (all sentences; tokenizer aligned with the
  whitelist builder so ``p99`` stays whole) must casefold-match the
  whitelist (possessive stripped) unless it is in a closed skip set:
  articles, conjunctions {and, or, but, nor, yet, so}, the recorded
  preposition list, pronouns, copulas/auxiliaries, duration units,
  generic heads, or CLAIM_VERBS {built, created, developed, delivered,
  shipped, using, joined, joining, expanded, led, managed, designed,
  implemented, launched}; numerics never match ``_WORD_RE``. The
  round-2d boundary pins are superseded into rejection locks and the
  ``FAITHFUL_SQL_TEXT`` fixture's invented ``data`` removed (Daniel
  B+C+D approval). Trade-off: assisted rewrites are confined to
  fact/profile vocabulary plus closed function words; freer paraphrase
  degrades to strict fallback. Residual: an employer asserted only with
  skip-set words (e.g. a generic head) is unexamined by this scan.
  Round-2g extension (Daniel de-skip waiver #6): CLAIM_VERBS loses the
  responsibility class {led, managed} — verbs asserting supervision over
  people (siblings {supervised, oversaw, directed, mentored, headed}
  were never skip and stay whitelist-or-flag); final CLAIM_VERBS exactly
  {built, created, developed, delivered, shipped, using, joined,
  joining, expanded, designed, implemented, launched}. Fact-supported
  responsibility verbs still pass via the fact-token whitelist. Residual
  probe surface: generic heads, the remaining action verbs, and function
  words in the skip sets.
  Round-2h extension (Daniel empty-CLAIM_VERBS waiver #7): the verb skip
  set is removed entirely — any exempt verb asserts an unperformed
  action (spec.md:489/:999), so verb tokens are whitelist-or-flag like
  any content token (fact-supported verbs still pass, e.g. ``built`` /
  ``shipped`` / ``using`` in fact text). Skip sets are now exactly:
  articles, conjunctions, prepositions, pronouns, copulas/auxiliaries,
  duration units, generic heads (numerics never match ``_WORD_RE``).
  Daniel-approved fixture alignment accompanied this round: paraphrase
  fixture/claim verbs aligned to the fact verb ``Built`` (facts
  untouched; the round-2g duplicate-id payload literal now references
  the aligned constant). Residual: employers asserted only with
  remaining skip-set words (e.g. generic heads) stay unexamined.
  Round-2i extension (Daniel pure-containment waiver #8): the universal
  whitelist scan is superseded by PURE SUBSEQUENCE CONTAINMENT — a
  resolved-evidence claim's token sequence (reading-order ``_WORD_RE`` /
  ``_NUMBER_RE`` merge, casefolded, possessive stripped, numerics
  comma-normalized) must embed in-order in the concatenation of its
  evidence facts' token sequences (``evidence_ids`` order), with NO
  exemptions (variant (i); the articles-exempt variant was
  break-identical in simulation). Every greedily-unmatched token is
  named in the E004 violation (message shape unchanged). The
  capitalized/pair checks are subsumed (a token they flag is
  non-whitelisted, hence absent from the fact, hence unmatched) and
  removed with their whitelist; the known-other-employer check stays
  (employer identity is not expressible by embedding). Recorded
  consequence: assisted rewrites are fact-subsequence-only — deletions
  pass, added words never do, including profile-whitelisted employer
  names absent from the fact (``FAITHFUL_REST_TEXT`` aligned to
  fact-verbatim; 9 allowance probes superseded into rejection locks).
  Residual: none under the frozen claim shape — any token not in the
  evidence facts in order fails.
  Round-2j extension (Daniel identity-or-reject waiver #9): pure
  subsequence containment is superseded by TOKEN IDENTITY for modified
  claims — a modified claim's token sequence must EQUAL its evidence
  facts' concatenated token sequence (``evidence_ids`` order), so
  deletions are rejected too (deleting ``never`` flipped meaning under
  containment, spec.md:999). The E004 violation names the symmetric
  token difference (added + missing; first differing token for pure
  reorders) in the unchanged message shape. Unmodified claims keep
  E009 raw-text exactness; the known-other-employer check stays.
  Recorded consequence: assisted rewrites are now fact-verbatim or
  rejected — any token difference degrades to strict fallback
  (deletion-only positive superseded into a rejection lock).
  Residual: none under the frozen claim shape.
  Round-2k extension (Daniel raw-verbatim waiver #10): token
  identity is superseded by RAW VERBATIM for modified claims —
  claim text (strip ends only; no case/punct/internal-whitespace/
  numeric normalization) must EQUAL its evidence facts' texts
  joined by a single space in ``evidence_ids`` order, so a sign
  flip (``+30%`` vs ``-30%``) fails though token-equal
  (spec.md:489/:999). The E004 violation keeps its message shape:
  symmetric token difference when non-empty, otherwise both first
  differing whitespace-delimited raw tokens. Unmodified claims
  keep E009 exactness (no strip — recorded asymmetry; no locked
  case exercises it); the known-employer check stays.
  Residual: none under the frozen claim shape.
  Round-2l extension (Daniel exactly-one waiver #11): the
  raw-verbatim target is THE single cited fact — a modified claim
  citing !=1 evidence ids (cited entries; duplicates count) fails
  an E004 cardinality violation ("modified with {n} evidence ids
  {...}; exactly one required") regardless of content, so
  concatenating two achievements verbatim no longer passes
  (spec.md:491/:777, spec 06: one original achievement per
  rewrite). The multi-fact join is removed; single-ID raw/sign
  naming is unchanged. Unconstructible through the assisted
  adapter (single ``evidence_id`` output schema) — the verifier
  gate is the enforcement point (recorded).
  Residual: none under the frozen claim shape.
- E008 is an internal before/after ``model_dump`` self-check; byte-identity
  after verification is its regression assertion (spec 05), and no input
  constructible here can trip it because the engine writes nothing.
- E012's requirement-existence half has no carrier field on ``TailoredCV``
  (claims reference facts, not requirements) and is unconstructible here;
  only the source-quote half is enforced, when both ``job_spec`` and
  ``cleaned_text`` are supplied.
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Iterable

from pydantic import ValidationError

from fit_cv.models import (
    AuditResult,
    CareerProfile,
    EvidenceFact,
    Experience,
    JobSpec,
    Project,
    SourceQuoteError,
    TailoredCV,
    validate_source_quotes,
)

_NUMBER_RE = re.compile(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?")
_DATE_TOKEN_RE = re.compile(r"\d{4}-\d{2}")
_ALLOWED_SECTIONS = {"experience", "projects"}


def _number_values(text: str) -> set[float]:
    return {
        float(match.group(0).replace(",", "")) for match in _NUMBER_RE.finditer(text)
    }


_WORD_RE = re.compile(r"[A-Za-z][A-Za-z0-9]*(?:[-'’][A-Za-z0-9]+)*")


def _sequence_tokens(text: str) -> list[tuple[str, str]]:
    """Reading-order ``(normalized, display)`` tokens for containment.

    Non-overlapping merge of ``_WORD_RE`` and ``_NUMBER_RE`` matches by
    start offset (earliest start wins; on an alphanumeric token like
    ``p99`` the word match starts first and the inner number match is
    dropped). Words: possessive stripped, casefolded for matching.
    Numbers: commas removed (``1,000`` == ``1000``).
    """
    matches = [(m.start(), m.end(), m.group(0), True) for m in _WORD_RE.finditer(text)]
    matches += [
        (m.start(), m.end(), m.group(0), False) for m in _NUMBER_RE.finditer(text)
    ]
    matches.sort(key=lambda item: (item[0], -(item[1] - item[0])))
    tokens: list[tuple[str, str]] = []
    covered_end = -1
    for start, end, raw, is_word in matches:
        if start < covered_end:
            continue
        covered_end = end
        if is_word:
            display = _POSSESSIVE_RE.sub("", raw)
            tokens.append((display.casefold(), display))
        else:
            tokens.append((raw.replace(",", ""), raw))
    return tokens


_POSSESSIVE_RE = re.compile(r"['’]s$", re.IGNORECASE)
# Round-2i (Daniel waiver #8): the round-2f/2h universal-scan skip sets
# are removed with the scan — pure subsequence containment (see the E004
# block) has no exemptions.


def verify_cv(
    profile: CareerProfile,
    cv: TailoredCV,
    *,
    job_spec: JobSpec | None = None,
    cleaned_text: str | None = None,
    approved_evidence_ids: Iterable[str] = (),
) -> AuditResult:
    """Verify *cv* against *profile* under rules E001-E012; never raises."""
    profile_before = profile.model_dump()

    # E011 first, on a revalidated copy: a schema-broken cv (e.g. built via
    # model_construct) must report E011 instead of crashing the claim loop.
    try:
        checked = TailoredCV.model_validate(cv.model_dump())
    except (ValidationError, AttributeError) as exc:
        return AuditResult(
            passed=False,
            violations=[
                f"E011: TailoredCV schema revalidation failed ({type(exc).__name__})"
            ],
            warnings=[],
            evidence_coverage=0.0,
            review_status="failed",
        )

    facts_by_id: dict[str, EvidenceFact] = {}
    parent_by_fact_id: dict[str, Experience | Project] = {}
    for experience in profile.experience:
        for fact in experience.achievements:
            facts_by_id[fact.id] = fact
            parent_by_fact_id[fact.id] = experience
    for project in profile.projects:
        for fact in project.achievements:
            facts_by_id[fact.id] = fact
            parent_by_fact_id[fact.id] = project

    profile_skill_ids = {skill.id for skill in profile.skills}
    all_employers = {experience.company for experience in profile.experience}
    approved = set(approved_evidence_ids)
    violations: list[str] = []

    # E002: every included skill exists in the profile.
    for skill_id in dict.fromkeys(checked.skill_ids):
        if skill_id not in profile_skill_ids:
            violations.append(f"E002: skill {skill_id!r} not in profile")

    # E006: title is an approved professional title ("" when none approved).
    titles = profile.professional_titles
    if titles:
        if checked.title not in titles:
            violations.append(
                f"E006: title {checked.title!r} not an approved professional title"
            )
    elif checked.title != "":
        violations.append(
            f"E006: title {checked.title!r} but profile has no approved titles"
        )

    # E007: sections subset; evidence facts are experience/project facts by
    # construction of the index above (unresolved ids are E001, not E007).
    bad_sections = [s for s in checked.selected_sections if s not in _ALLOWED_SECTIONS]
    if bad_sections:
        violations.append(
            f"E007: selected_sections outside experience/projects: {bad_sections!r}"
        )

    resolved_claims = 0
    for index, claim in enumerate(checked.selected_claims):
        evidence_ids = claim.evidence_ids
        resolved_facts = [
            facts_by_id[evidence_id]
            for evidence_id in evidence_ids
            if evidence_id in facts_by_id
        ]

        # E001: evidence non-empty and every id resolves.
        if not evidence_ids or len(resolved_facts) != len(evidence_ids):
            violations.append(
                f"E001: claim {index} evidence_ids {evidence_ids!r} do not all resolve"
            )
        else:
            resolved_claims += 1

        # E003: every number in claim text appears in its evidence facts.
        evidence_numbers: set[float] = set()
        for fact in resolved_facts:
            evidence_numbers |= _number_values(fact.text)
        stray_numbers = sorted(_number_values(claim.text) - evidence_numbers)
        if stray_numbers:
            violations.append(
                f"E003: claim {index} numbers {stray_numbers!r} not in evidence facts"
            )

        # E004 (known employer): a profile employer named in claim text must
        # be the parent employer of its (experience) evidence; project-only
        # claims skip this check (recorded choice).
        parent_employers = {
            parent.company
            for fact in resolved_facts
            if isinstance((parent := parent_by_fact_id[fact.id]), Experience)
        }
        experience_evidence = any(
            isinstance(parent_by_fact_id[fact.id], Experience)
            for fact in resolved_facts
        )
        foreign = (
            sorted(
                employer
                for employer in all_employers - parent_employers
                if employer and employer.casefold() in claim.text.casefold()
            )
            if experience_evidence
            else []
        )
        if foreign:
            violations.append(
                f"E004: claim {index} names employer(s) {foreign!r} outside its evidence"
            )

        # E004 (invented proper noun; exactly-one raw-verbatim,
        # round-2l, Daniel waiver #11 — supersedes round-2k join):
        # a MODIFIED claim must cite exactly one evidence id
        # (cited entries; duplicates count as entries) —
        # spec.md:491/:777 and spec 06 require one original
        # achievement per rewrite, so concatenating two facts
        # verbatim fails cardinality regardless of content. With
        # exactly one cited id and resolved evidence, its raw
        # text (strip ends only; no case/punct/internal-
        # whitespace/numeric normalization) must EQUAL that
        # single fact's raw text — additions, deletions AND sign
        # flips rejected, so deleting `never`, adding
        # `without`/an invented employer, and `+30%` for `-30%`
        # all fail. That violation keeps the existing E004
        # message shape: symmetric token difference (added claim
        # tokens + missing fact tokens) when non-empty, otherwise
        # both first differing whitespace-delimited raw tokens
        # (the sign case has empty token difference). Unmodified
        # claims are untouched here (E009 enforces raw exactness);
        # the known-employer check above stays. Spec.md:489
        # prohibits new employers. Conservative direction
        # unchanged: a false positive only degrades assisted to
        # strict fallback, it never passes a rewrite.
        if claim.modified and len(evidence_ids) != 1:
            violations.append(
                f"E004: claim {index} modified with {len(evidence_ids)} "
                f"evidence ids {evidence_ids!r}; exactly one required"
            )
        elif claim.modified and resolved_facts:
            claim_raw = claim.text.strip()
            target_raw = resolved_facts[0].text.strip()
            invented: set[str] = set()
            if claim_raw != target_raw:
                claim_tokens = _sequence_tokens(claim.text)
                target_tokens = [
                    token
                    for fact in resolved_facts
                    for token in _sequence_tokens(fact.text)
                ]
                claim_norm = [normalized for normalized, _d in claim_tokens]
                target_norm = [normalized for normalized, _d in target_tokens]
                excess = Counter(claim_norm) - Counter(target_norm)
                missing = Counter(target_norm) - Counter(claim_norm)
                claim_display: dict[str, str] = {}
                for normalized, display in claim_tokens:
                    claim_display.setdefault(normalized, display)
                fact_display: dict[str, str] = {}
                for normalized, display in target_tokens:
                    fact_display.setdefault(normalized, display)
                invented |= {claim_display[token] for token in excess}
                invented |= {fact_display[token] for token in missing}
                if not invented:
                    # Token-equal but raw-different (sign/case/punct/
                    # reorder): name both first differing raw tokens.
                    claim_raw_tokens = claim_raw.split()
                    target_raw_tokens = target_raw.split()
                    for idx in range(
                        max(len(claim_raw_tokens), len(target_raw_tokens))
                    ):
                        claim_tok = (
                            claim_raw_tokens[idx]
                            if idx < len(claim_raw_tokens)
                            else None
                        )
                        fact_tok = (
                            target_raw_tokens[idx]
                            if idx < len(target_raw_tokens)
                            else None
                        )
                        if claim_tok != fact_tok:
                            if claim_tok is not None:
                                invented.add(claim_tok)
                            if fact_tok is not None:
                                invented.add(fact_tok)
                            break
                if not invented:
                    # Split tokens identical: only internal
                    # whitespace differs — name first differing char.
                    for idx in range(max(len(claim_raw), len(target_raw))):
                        claim_char = claim_raw[idx] if idx < len(claim_raw) else ""
                        fact_char = target_raw[idx] if idx < len(target_raw) else ""
                        if claim_char != fact_char:
                            invented.add(
                                f"raw character {idx} {claim_char!r} != {fact_char!r}"
                            )
                            break

            if invented:
                violations.append(
                    f"E004: claim {index} names invented proper noun(s) {sorted(invented)!r} "
                    "not in evidence or profile"
                )

        # E005: YYYY-MM tokens must appear in fact text or parent dates.
        allowed_dates: set[str] = set()
        for fact in resolved_facts:
            allowed_dates |= set(_DATE_TOKEN_RE.findall(fact.text))
            parent = parent_by_fact_id[fact.id]
            if isinstance(parent, Experience):
                allowed_dates.add(parent.start_date)
                if parent.end_date is not None:
                    allowed_dates.add(parent.end_date)
        stray_dates = [
            token
            for token in _DATE_TOKEN_RE.findall(claim.text)
            if token not in allowed_dates
        ]
        if stray_dates:
            violations.append(
                f"E005: claim {index} dates {sorted(set(stray_dates))!r} not in evidence"
            )

        # E009: unmodified claims are strict rebuilds of a single fact.
        if not claim.modified:
            if len(evidence_ids) > 1:
                violations.append(
                    f"E009: claim {index} unmodified with multiple evidence ids {evidence_ids!r}"
                )
            elif len(resolved_facts) == 1 and claim.text != resolved_facts[0].text:
                violations.append(
                    f"E009: claim {index} strict text differs from source fact"
                )

        # E010 twin: rewritten claims require approval of their evidence.
        if claim.modified and not set(evidence_ids) <= approved:
            violations.append(f"E010: claim {index} rewritten without approval")

    # E012: source quotes verify against the cleaned job text (both inputs).
    if job_spec is not None and cleaned_text is not None:
        try:
            validate_source_quotes(job_spec, cleaned_text)
        except SourceQuoteError as exc:
            violations.append(f"E012: {exc}")

    # E008 self-check: the engine writes nothing, so this cannot trip on any
    # constructible input; it guards the invariant if that ever changes.
    if profile.model_dump() != profile_before:
        violations.append("E008: profile mutated during verification")

    coverage = (
        resolved_claims / len(checked.selected_claims)
        if checked.selected_claims
        else 0.0
    )
    passed = not violations
    return AuditResult(
        passed=passed,
        violations=violations,
        warnings=[],
        evidence_coverage=coverage,
        review_status="verified" if passed else "failed",
    )
