"""Tests for the README and terminal demo contract (M5-3; tasks/todo.md M5-3).

Frozen facts only, read as plain text (no new dependency). README.md at the repo
root names the five CLI commands, strict default, assisted labelling wording,
the six run artifacts and "ATS readiness" (spec.md FR-09 / FR-10);
docs/demo.md records the offline `fit-cv eval` table. Both files must be free of
the frozen list of guaranteed-ATS-compatibility claims.
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).parents[1]

FORBIDDEN_CLAIMS = (
    "guaranteed ats",
    "ats compatibility",
    "guaranteed compatibility",
    "will pass ats",
    "pass ats screening",
    "ats-friendly",
    "ats optimized",
    "ats-optimized",
    "beat the ats",
    "guarantees an interview",
    "guaranteed interview",
    "probability of an interview",
)

FIVE_COMMANDS = (
    "fit-cv init",
    "fit-cv score",
    "fit-cv apply",
    "fit-cv verify",
    "fit-cv eval",
)

SIX_ARTIFACTS = (
    "resume.pdf",
    "resume.json",
    "fit-report.md",
    "audit.json",
    "run.json",
    "job.json",
)


def _readme_path() -> Path:
    return ROOT / "README.md"


def _demo_path() -> Path:
    return ROOT / "docs" / "demo.md"


def _readme_text() -> str:
    path = _readme_path()
    assert path.is_file(), (
        f"README missing at {path}; M5-3 requires README.md at the repo root"
    )
    return path.read_text(encoding="utf-8")


def _demo_text() -> str:
    path = _demo_path()
    assert path.is_file(), (
        f"demo missing at {path}; M5-3 requires docs/demo.md recording the demo"
    )
    return path.read_text(encoding="utf-8")


def test_readme_exists_at_repo_root() -> None:
    path = _readme_path()
    assert path.is_file(), (
        f"README missing at {path}; M5-3 requires README.md at the repo root"
    )


def test_readme_names_all_five_commands() -> None:
    text = _readme_text()
    for command in FIVE_COMMANDS:
        assert command in text, f"README must name the command `{command}`"


def test_readme_states_strict_default_and_assisted_labelling() -> None:
    text = _readme_text()
    lowered = text.casefold()
    assert "strict" in lowered, "README must mention strict mode"
    assert "default" in lowered, "README must state that strict is the default"
    assert "structurally validated" in lowered, (
        "README must carry the assisted labelling wording 'structurally validated'"
    )
    assert "human-reviewed" in lowered, (
        "README must carry the assisted labelling wording 'human-reviewed'"
    )


def test_readme_names_all_six_run_artifacts() -> None:
    text = _readme_text()
    for artifact in SIX_ARTIFACTS:
        assert artifact in text, f"README must name the run artifact `{artifact}`"


def test_readme_uses_ats_readiness_wording() -> None:
    text = _readme_text()
    assert "ATS readiness" in text, "README must use the FR-09 wording 'ATS readiness'"


def test_readme_has_no_guaranteed_ats_claims() -> None:
    text = _readme_text()
    folded = text.casefold()
    hits = [claim for claim in FORBIDDEN_CLAIMS if claim in folded]
    assert not hits, f"README contains prohibited claim wording: {hits}"


def test_demo_records_eval_suite_and_has_no_guaranteed_ats_claims() -> None:
    text = _demo_text()
    assert "fit-cv eval" in text, "docs/demo.md must contain the `fit-cv eval` command"
    assert "5/5 passed" in text, (
        "docs/demo.md must record the offline five-case result '5/5 passed'"
    )
    folded = text.casefold()
    hits = [claim for claim in FORBIDDEN_CLAIMS if claim in folded]
    assert not hits, f"docs/demo.md contains prohibited claim wording: {hits}"


def test_readme_quick_start_sets_profile_as_executable_commands() -> None:
    """README quick-start sets FIT_CV_PROFILE as an executable command per shell.

    M-M5 follow-up: the profile setting must be a non-comment line, not a hint
    inside a `#` comment, and the eval invocation must follow it for both
    PowerShell and POSIX shells.
    """
    text = _readme_text()
    non_comment = [
        line for line in text.splitlines() if not line.strip().startswith("#")
    ]
    joinable = "\n".join(non_comment)

    ps_setting = '$env:FIT_CV_PROFILE = "examples/profile.yaml"'
    posix_setting = "export FIT_CV_PROFILE=examples/profile.yaml"
    eval_command = "uv run fit-cv eval"

    assert ps_setting in joinable, (
        "README quick-start must set FIT_CV_PROFILE for PowerShell as an "
        f"executable non-comment line containing: {ps_setting}"
    )
    assert posix_setting in joinable, (
        "README quick-start must set FIT_CV_PROFILE for POSIX as an "
        f"executable non-comment line containing: {posix_setting}"
    )

    for form in (ps_setting, posix_setting):
        setting_index = next(
            (i for i, line in enumerate(non_comment) if form in line), None
        )
        assert setting_index is not None, (
            f"README quick-start has no non-comment line containing: {form}"
        )
        later_eval = [
            i
            for i, line in enumerate(non_comment)
            if i > setting_index and eval_command in line
        ]
        assert later_eval, (
            f"README quick-start must invoke `{eval_command}` on a later "
            f"non-comment line after setting: {form}"
        )
