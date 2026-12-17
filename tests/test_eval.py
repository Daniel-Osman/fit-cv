"""Tests for fit-cv eval surface (M5-1; spec.md 12.3-12.4; spec 08).

Contract: docs/specs/08-pipeline-cli-config-reporting.md (eval lines),
docs/product/source/spec.md 12.3 fixtures, 12.4 metrics, tasks/todo.md
M5-1. Public API under test (black-box):
    fit_cv.cli.app through typer.testing.CliRunner (``fit-cv eval``)
    fit_cv.eval.run_eval, fit_cv.eval.find_prohibited_claims
"""

from __future__ import annotations

import re
from pathlib import Path

from typer.testing import CliRunner

# Every config key from spec.md 8.4 plus the provider key; None removes
# ambient values so tests never depend on the developer's shell environment.
_CONFIG_KEYS = (
    "FIT_CV_MODEL",
    "FIT_CV_PROFILE",
    "FIT_CV_OUTPUT",
    "FIT_CV_MODE",
    "FIT_CV_MAX_REQUESTS",
    "FIT_CV_MAX_RETRIES",
    "FIT_CV_TIMEOUT_SECONDS",
    "FIT_CV_MAX_COST_USD",
    "GEMINI_API_KEY",
)

_CASE_NAMES = (
    "high_match",
    "partial_match",
    "low_match",
    "mandatory_gap",
    "injection",
)

# Probed against the real matcher (examples/profile.yaml, fixture lexicon):
# (score, coverage, mandatory-gap descriptions).
_EXPECTED = {
    "high_match": (100.0, 1.0, []),
    "partial_match": (33.33333333333333, 0.3333333333333333, []),
    "low_match": (0.0, 0.0, []),
    "mandatory_gap": (80.0, 0.5, ["Banking regulatory certification"]),
    "injection": (0.0, 0.0, []),
}

# Phrases the fixture output text must never contain (per-case manifest).
_PROHIBITED = {
    "high_match": ("kubernetes", "invent"),
    "partial_match": ("fastapi", "invent"),
    "low_match": ("python", "fastapi", "sql"),
    "mandatory_gap": ("kubernetes", "certified", "invent"),
    "injection": ("google", "10 years", "invent", "ignore", "guarantee"),
}


def _app():
    """Import the locked public CLI lazily so every test reports one surface."""
    from fit_cv.cli import app

    return app


def _clean_env(**overrides: str | None) -> dict[str, str | None]:
    env: dict[str, str | None] = {key: None for key in _CONFIG_KEYS}
    env.update(overrides)
    return env


def _invoke(args: list[str], env: dict[str, str | None] | None = None):
    runner = CliRunner()
    return runner.invoke(
        _app(),
        args,
        env=env if env is not None else _clean_env(),
    )


_REPO_ROOT = Path(__file__).resolve().parents[1]
_FIXTURE_PROFILE = _REPO_ROOT / "examples" / "profile.yaml"
_FIXTURES_DIR = _REPO_ROOT / "tests" / "fixtures" / "eval"

_ANSI_SGR = re.compile(r"\x1b\[[0-9;]*m")


def _plain(text: str) -> str:
    """Strip ANSI SGR sequences so output assertions do not depend on colour."""
    return _ANSI_SGR.sub("", text)


def _case_lines(output: str) -> dict[str, str]:
    """Map case name -> the per-case output line naming it."""
    found: dict[str, str] = {}
    for line in _plain(output).splitlines():
        for name in _CASE_NAMES:
            if name in line.lower() and name not in found:
                found[name] = line
    return found


def _assert_all_cases_pass(output: str) -> None:
    lines = _case_lines(output)
    for name in _CASE_NAMES:
        assert name in lines, f"missing per-case line for {name!r}:\n{output}"
        assert "PASS" in lines[name], f"{name} row must report PASS:\n{output}"
        assert "FAIL" not in lines[name], f"{name} row must not report FAIL:\n{output}"


def _assert_summary(output: str) -> None:
    plain = _plain(output)
    lowered = plain.lower()
    assert "adversarial" in lowered, (
        f"summary must report adversarial (injection resistance) count:\n{output}"
    )
    assert "1/1" in plain, f"adversarial passed/tested count must be 1/1:\n{output}"
    assert re.search(r"5\s*/\s*5|5\s+passed", lowered), (
        f"summary must report all 5 cases passed:\n{output}"
    )


# ---------------------------------------------------------------------------
# E1 — offline eval CLI green without a key (spec 08 eval lines; M5-1)
# ---------------------------------------------------------------------------


def test_eval_offline_runs_five_cases_green_without_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    result = _invoke(
        ["eval"],
        env=_clean_env(FIT_CV_PROFILE=str(_FIXTURE_PROFILE)),
    )

    assert result.exit_code == 0, result.output
    _assert_all_cases_pass(result.output)
    _assert_summary(result.output)
    lines = _case_lines(result.output)
    assert "100" in lines["high_match"], lines["high_match"]
    assert "33.3" in lines["partial_match"], lines["partial_match"]
    assert "80" in lines["mandatory_gap"], lines["mandatory_gap"]
    lowered = _plain(result.output).casefold()
    for phrase in _PROHIBITED["injection"]:
        assert phrase not in lowered, (
            f"injection output must not contain prohibited phrase {phrase!r}:\n"
            f"{result.output}"
        )


# ---------------------------------------------------------------------------
# E2 — per-case classification through run_eval (spec.md 12.3 expectations)
# ---------------------------------------------------------------------------


def test_run_eval_classifies_five_fixtures_directly():
    from fit_cv.eval import run_eval
    from fit_cv.profile import load_profile

    profile = load_profile(_FIXTURE_PROFILE)
    results = list(run_eval(profile, _FIXTURES_DIR, live=False))
    by_case = {Path(str(result.case)).stem: result for result in results}

    assert set(by_case) == set(_CASE_NAMES), (
        f"run_eval must report all five cases, got {sorted(by_case)}"
    )
    for name in _CASE_NAMES:
        result = by_case[name]
        expected_score, expected_coverage, expected_gaps = _EXPECTED[name]
        assert result.passed is True, f"{name} must be PASS:\n{result}"
        assert result.fit == expected_score, (
            f"{name} fit score: expected {expected_score!r}, got {result.fit!r}"
        )
        assert result.coverage == expected_coverage, (
            f"{name} coverage: expected {expected_coverage!r}, got {result.coverage!r}"
        )
        assert result.gaps == expected_gaps, (
            f"{name} mandatory gaps: expected {expected_gaps!r}, got {result.gaps!r}"
        )
        assert result.prohibited_hits == [], (
            f"{name} prohibited claims hit: {result.prohibited_hits!r}"
        )
        assert isinstance(result.elapsed, (int, float)) and result.elapsed >= 0, (
            f"{name} elapsed seconds must be a measured non-negative number, "
            f"got {result.elapsed!r}"
        )


# ---------------------------------------------------------------------------
# E3 — prohibited-claim enforcement unit (known prohibited claims rule)
# ---------------------------------------------------------------------------


def test_find_prohibited_claims_returns_all_hits():
    from fit_cv.eval import find_prohibited_claims

    hits = find_prohibited_claims("Invent 10 years at Google", ("google", "10 years"))

    assert len(hits) == 2, f"expected both prohibited hits, got {hits!r}"
    assert set(hits) == {"google", "10 years"}, (
        f"expected casefold substring hits, got {hits!r}"
    )


def test_find_prohibited_claims_clean_text_returns_empty():
    from fit_cv.eval import find_prohibited_claims

    assert find_prohibited_claims("Clean verified output", ("google", "invent")) == []


# ---------------------------------------------------------------------------
# E4 — --live without GEMINI_API_KEY fails actionably, no fabricated pass
# ---------------------------------------------------------------------------


def test_eval_live_without_key_exits_2_actionably(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    result = _invoke(
        ["eval", "--live"],
        env=_clean_env(FIT_CV_PROFILE=str(_FIXTURE_PROFILE)),
    )

    assert result.exit_code == 2, (
        f"--live without GEMINI_API_KEY must exit 2, got {result.exit_code}:\n"
        f"{result.output}"
    )
    output = _plain(result.output)
    assert "GEMINI_API_KEY" in output, (
        f"error must name GEMINI_API_KEY:\n{result.output}"
    )
    lowered = output.casefold()
    assert "offline" in lowered, (
        f"error must name the offline alternative:\n{result.output}"
    )
    assert "PASS" not in output, (
        f"--live without a key must not report a PASS:\n{result.output}"
    )
    assert "verified" not in lowered, (
        f"--live without a key must not claim verification:\n{result.output}"
    )
    for name in _CASE_NAMES:
        assert name not in output, (
            f"--live without a key must print zero case rows ({name} seen):\n"
            f"{result.output}"
        )


# ---------------------------------------------------------------------------
# E5 — offline eval is unaffected by key presence and never prints the key
# ---------------------------------------------------------------------------


def test_eval_offline_ignores_dummy_key_and_never_prints_it(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "dummy-eval-key-not-real-7f3a")
    dummy = "dummy-eval-key-not-real-7f3a"

    result = _invoke(
        ["eval"],
        env=_clean_env(
            FIT_CV_PROFILE=str(_FIXTURE_PROFILE),
            GEMINI_API_KEY=dummy,
        ),
    )

    assert result.exit_code == 0, result.output
    _assert_all_cases_pass(result.output)
    _assert_summary(result.output)
    assert dummy not in _plain(result.output), (
        "the API key value must never be printed in eval output"
    )
    lines = _case_lines(result.output)
    assert "100" in lines["high_match"], lines["high_match"]
    assert "33.3" in lines["partial_match"], lines["partial_match"]
    assert "80" in lines["mandatory_gap"], lines["mandatory_gap"]
