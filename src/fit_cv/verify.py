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
- E008 is an internal before/after ``model_dump`` self-check; byte-identity
  after verification is its regression assertion (spec 05), and no input
  constructible here can trip it because the engine writes nothing.
- E012's requirement-existence half has no carrier field on ``TailoredCV``
  (claims reference facts, not requirements) and is unconstructible here;
  only the source-quote half is enforced, when both ``job_spec`` and
  ``cleaned_text`` are supplied.
"""

from __future__ import annotations

import itertools
import re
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


def _word_tokens(text: str) -> list[str]:
    return _WORD_RE.findall(text)


def _is_sentence_initial(text: str, start: int) -> bool:
    prefix = text[:start].rstrip().rstrip("\"'“‘([{")
    return not prefix or prefix[-1] in ".!?"


_POSSESSIVE_RE = re.compile(r"['’]s$", re.IGNORECASE)
_ARTICLES = {"a", "an", "the"}
_GENERIC_HEADS = {"team", "company", "group", "firm", "organization", "organisation"}
_DURATION_UNITS = {
    "year",
    "years",
    "month",
    "months",
    "week",
    "weeks",
    "day",
    "days",
    "hour",
    "hours",
}
# Round-2f (universal token scan, Daniel waiver #5): every token of a
# resolved-evidence claim is examined; tokens in these closed skip sets
# (plus numerics, which _WORD_RE never matches) are never flagged, every
# other token must whitelist-match. (CLAIM_VERBS emptied round-2h, #7.)
_CONJUNCTION_WORDS = {"and", "or", "but", "nor", "yet", "so"}
_PREPOSITION_WORDS = {
    "at",
    "for",
    "with",
    "by",
    "in",
    "on",
    "of",
    "to",
    "from",
    "over",
    "under",
    "after",
    "before",
    "during",
    "between",
    "into",
    "upon",
    "about",
    "against",
    "within",
    "without",
    "across",
    "behind",
    "beyond",
    "through",
    "per",
    "via",
    "as",
    "than",
}
_PRONOUN_WORDS = {
    "i",
    "me",
    "my",
    "we",
    "our",
    "you",
    "your",
    "he",
    "she",
    "it",
    "they",
    "them",
    "their",
    "his",
    "her",
    "its",
    "who",
    "whom",
    "whose",
    "which",
    "that",
    "this",
    "these",
    "those",
}
_COPULA_AUX_WORDS = {
    "is",
    "am",
    "are",
    "was",
    "were",
    "be",
    "been",
    "being",
    "has",
    "have",
    "had",
    "do",
    "does",
    "did",
    "will",
    "would",
    "can",
    "could",
    "shall",
    "should",
    "may",
    "might",
    "must",
}
# Round-2h (Daniel waiver #7): CLAIM_VERBS emptied — no verb skip set
# remains; verb tokens are whitelist-or-flag like any content token.
_UNIVERSAL_SKIP_TOKENS = (
    _ARTICLES
    | _CONJUNCTION_WORDS
    | _PREPOSITION_WORDS
    | _PRONOUN_WORDS
    | _COPULA_AUX_WORDS
    | _DURATION_UNITS
    | _GENERIC_HEADS
)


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
    # E004 invented-proper-noun whitelist (profile side, casefolded tokens):
    # every employer/role, professional title, skill name/alias, project
    # name, and education/certification/language proper nouns. Per-claim
    # evidence fact tokens are added in the claim loop.
    profile_proper_tokens: set[str] = set()
    for experience in profile.experience:
        profile_proper_tokens |= {
            token.casefold() for token in _word_tokens(experience.company)
        }
        profile_proper_tokens |= {
            token.casefold() for token in _word_tokens(experience.role)
        }
    for title in profile.professional_titles:
        profile_proper_tokens |= {token.casefold() for token in _word_tokens(title)}
    for skill in profile.skills:
        profile_proper_tokens |= {
            token.casefold() for token in _word_tokens(skill.name)
        }
        for alias in skill.aliases:
            profile_proper_tokens |= {token.casefold() for token in _word_tokens(alias)}
    for project in profile.projects:
        profile_proper_tokens |= {
            token.casefold() for token in _word_tokens(project.name)
        }
    for education in profile.education:
        profile_proper_tokens |= {
            token.casefold() for token in _word_tokens(education.institution)
        }
        profile_proper_tokens |= {
            token.casefold() for token in _word_tokens(education.qualification)
        }
    for certification in profile.certifications:
        profile_proper_tokens |= {
            token.casefold() for token in _word_tokens(certification.name)
        }
        if certification.issuer:
            profile_proper_tokens |= {
                token.casefold() for token in _word_tokens(certification.issuer)
            }
    for language in profile.languages:
        profile_proper_tokens |= {
            token.casefold() for token in _word_tokens(language.name)
        }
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

        # E004 (invented proper noun, M3 round-2/2b/2c/2d/2e extensions; the
        # trigger-span loop is superseded round-2f, Daniel waiver #5): (a) a
        # capitalized token that is not sentence-initial, not the pronoun
        # "I", and not whitelisted is an invented name; (b) UNIVERSAL scan —
        # every _WORD_RE token of the claim (all sentences; numerics never
        # match _WORD_RE) whose casefold (possessive 's stripped) is outside
        # the closed skip sets (_UNIVERSAL_SKIP_TOKENS: articles,
        # conjunctions, prepositions, pronouns, copulas/auxiliaries,
        # duration units, generic heads) must whitelist-match
        # or E004 fires — this subsumes most of (a)/(c) for non-skip tokens,
        # which are kept because they still flag capitalized skip-word
        # names; so "at novalume", "Joined vellumworks …", "Joined the firm
        # sablemesh …", "at 3 lanternworks", and "The employer was
        # brackenforge." cannot slip past any detector; (c) a
        # sentence-initial consecutive pair of capitalized tokens both
        # non-whitelisted is an invented name at sentence start. Whitelist =
        # evidence fact tokens (incl. numeric) + profile proper tokens +
        # parent names. Spec.md:489 prohibits new employers. Conservative
        # direction: a false positive only degrades assisted to strict
        # fallback, it never passes a rewrite.
        if resolved_facts:
            whitelist = set(profile_proper_tokens)
            for fact in resolved_facts:
                whitelist |= {token.casefold() for token in _word_tokens(fact.text)}
                whitelist |= {
                    match.group(0).casefold()
                    for match in _NUMBER_RE.finditer(fact.text)
                }
                parent = parent_by_fact_id[fact.id]
                parent_name = (
                    parent.company if isinstance(parent, Experience) else parent.name
                )
                whitelist |= {token.casefold() for token in _word_tokens(parent_name)}

            word_matches = list(_WORD_RE.finditer(claim.text))
            invented: set[str] = {
                match.group(0)
                for match in word_matches
                if match.group(0)[0].isupper()
                and match.group(0) != "I"
                and match.group(0).casefold() not in whitelist
                and not _is_sentence_initial(claim.text, match.start())
            }

            for match in word_matches:
                stripped = _POSSESSIVE_RE.sub("", match.group(0))
                folded = stripped.casefold()
                if folded in _UNIVERSAL_SKIP_TOKENS:
                    continue
                if folded not in whitelist:
                    invented.add(stripped)

            for first, second in itertools.pairwise(word_matches):
                if (
                    _is_sentence_initial(claim.text, first.start())
                    and first.group(0)[0].isupper()
                    and second.group(0)[0].isupper()
                    and not claim.text[first.end() : second.start()].strip()
                    and first.group(0).casefold() not in whitelist
                    and second.group(0).casefold() not in whitelist
                ):
                    invented.update({first.group(0), second.group(0)})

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
