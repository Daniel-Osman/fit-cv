"""Black-box tests for fit-cv score (M2-5; contract spec 04 + spec 08).

Contract: docs/specs/04-matching-scoring.md, docs/specs/08-pipeline-cli-config-reporting.md,
tasks/todo.md M2-5. Public API under test (black-box):
    fit_cv.cli.app invoked through typer.testing.CliRunner with the module-level
    extraction seam ``fit_cv.cli.extract_job_requirements`` monkeypatched (no
    network, no live model).
"""

from __future__ import annotations

from pathlib import Path

from typer.testing import CliRunner

from fit_cv.llm import AiError, BudgetError
from fit_cv.models import JobRequirement, JobSpec

_CONFIG_KEYS = (
    "FIT_CV_MODEL",
    "FIT_CV_PROFILE",
    "FIT_CV_OUTPUT",
    "FIT_CV_MODE",
    "FIT_CV_MAX_REQUESTS",
    "FIT_CV_MAX_RETRIES",
    "FIT_CV_TIMEOUT_SECONDS",
    "FIT_CV_MAX_COST_USD",
)

PROFILE_YAML = """\
schema_version: 1
identity:
  name: "Alex Smith"
  email: "alex@example.com"
skills:
  - id: skill_python
    name: "Python"
    aliases: ["Python 3"]
  - id: skill_sql
    name: "SQL"
    aliases: []
experience:
  - id: exp_001
    role: "Software Developer"
    company: "Example Co"
    start_date: "2020-01"
    end_date: "2025-01"
    achievements:
      - id: fact_python
        text: "Built Python services."
        skill_ids: ["skill_python"]
        metrics: {}
        tags: ["backend"]
      - id: fact_sql
        text: "Modeled SQL schemas."
        skill_ids: ["skill_sql"]
        metrics: {}
        tags: ["database"]
projects: []
education: []
certifications: []
languages: []
"""

INVALID_PROFILE_YAML = PROFILE_YAML + "unexpected_top_level: true\n"

JOB_TEXT = """\
Backend Engineer

Strong Python experience
Solid SQL skills
Experience with Kubernetes
"""


def _app():
    from fit_cv.cli import app

    return app


def _clean_env(**overrides: str | None) -> dict[str, str | None]:
    env: dict[str, str | None] = {key: None for key in _CONFIG_KEYS}
    env.update(overrides)
    return env


def _invoke(args: list[str], env: dict[str, str | None] | None = None):
    runner = CliRunner()
    return runner.invoke(_app(), args, env=env if env is not None else _clean_env())


def _write_fixture(
    tmp_path: Path, profile_text: str = PROFILE_YAML
) -> tuple[Path, Path]:
    profile = tmp_path / "profile.yaml"
    profile.write_text(profile_text, encoding="utf-8")
    job = tmp_path / "job.txt"
    job.write_text(JOB_TEXT, encoding="utf-8")
    return profile, job


def _install_extract(monkeypatch, fake) -> None:
    """Install *fake* at the locked CLI extraction seam (no model kwarg)."""
    import fit_cv.cli

    monkeypatch.setattr(fit_cv.cli, "extract_job_requirements", fake, raising=False)


def _requirement(
    req_id: str,
    description: str,
    category: str,
    priority: str,
) -> JobRequirement:
    return JobRequirement(
        id=req_id,
        description=description,
        category=category,
        priority=priority,
        source_quote=description,
    )


def _spec(source_hash: str, requirements: list[JobRequirement]) -> JobSpec:
    return JobSpec(
        title="Backend Engineer",
        company="Example Co",
        requirements=requirements,
        source_hash=source_hash,
    )


def _standard_spec(source_hash: str) -> JobSpec:
    return _spec(
        source_hash,
        [
            _requirement(
                "req_python", "Strong Python experience", "technical_skill", "required"
            ),
            _requirement("req_sql", "Solid SQL skills", "technical_skill", "required"),
            _requirement(
                "req_k8s",
                "Experience with Kubernetes",
                "preferred_qualification",
                "preferred",
            ),
        ],
    )


def _fake_for(builder):
    def fake_extract(text, *, source_hash, settings):
        return builder(source_hash)

    return fake_extract


def _assert_clean_failure(result, expected_code: int) -> None:
    assert result.exit_code == expected_code, (
        f"expected exit {expected_code}, got {result.exit_code}:\n{result.output}"
    )
    assert "error:" in result.output, (
        f"failure must print a sanitized 'error:' line:\n{result.output}"
    )
    assert "Traceback" not in result.output, (
        f"failure must not leak a traceback:\n{result.output}"
    )
    assert "Fit score:" not in result.output, (
        f"a failed run must not print a fit report:\n{result.output}"
    )
    assert "Fit score:" not in result.stdout, (
        f"a failed run must not print a fit report to stdout:\n{result.stdout}"
    )


# ---------------------------------------------------------------------------
# Report content (FR-04, spec 04)
# ---------------------------------------------------------------------------


def test_score_report_matches_hand_computed_fit(tmp_path, monkeypatch):
    profile, job = _write_fixture(tmp_path)
    _install_extract(monkeypatch, _fake_for(_standard_spec))

    result = _invoke(["score", str(job), "--profile", str(profile)])

    assert result.exit_code == 0, result.output
    lines = result.output.splitlines()
    assert len(lines) == 6, f"report must be exactly six lines:\n{result.output}"
    assert lines[0] == "Fit score: 80.0/100 (documented coverage)", lines[0]
    assert lines[1] == "Coverage: 66.7%", lines[1]

    # technical_skill(40, mean 1.0) + preferred_qualification(10, mean 0.0):
    # 100 * (40*1 + 10*0) / 50 = 80.0; coverage = 2/3 -> 66.7%.
    assert lines[2].startswith(
        "- [matched] Strong Python experience (evidence: fact_python) \u2014 "
    ), lines[2]
    assert lines[2].split(" \u2014 ", 1)[1].strip(), lines[2]
    assert lines[3].startswith(
        "- [matched] Solid SQL skills (evidence: fact_sql) \u2014 "
    ), lines[3]
    assert lines[3].split(" \u2014 ", 1)[1].strip(), lines[3]
    assert lines[4].startswith(
        "- [unknown] Experience with Kubernetes (evidence: none) \u2014 "
    ), lines[4]
    assert lines[4].split(" \u2014 ", 1)[1].strip(), lines[4]
    assert lines[5] == "Mandatory gaps: none", lines[5]

    lowered = result.output.lower()
    assert "interview probability" not in lowered, result.output
    assert "guaranteed" not in lowered, result.output
    assert "[stub]" not in lowered, result.output


def test_score_report_is_reproducible_across_runs(tmp_path, monkeypatch):
    profile, job = _write_fixture(tmp_path)
    _install_extract(monkeypatch, _fake_for(_standard_spec))
    args = ["score", str(job), "--profile", str(profile)]

    first = _invoke(args)
    second = _invoke(args)

    assert first.exit_code == 0, first.output
    assert second.exit_code == 0, second.output
    assert (
        first.output.splitlines()[0] == "Fit score: 80.0/100 (documented coverage)"
    ), first.output
    assert "[stub]" not in first.output.lower(), first.output
    assert first.output == second.output, (
        f"same inputs must produce a byte-identical report:\n"
        f"--- first ---\n{first.output}\n--- second ---\n{second.output}"
    )


def test_score_assisted_mode_does_not_change_score_path(tmp_path, monkeypatch):
    profile, job = _write_fixture(tmp_path)
    _install_extract(monkeypatch, _fake_for(_standard_spec))

    strict = _invoke(["score", str(job), "--profile", str(profile)])
    assisted = _invoke(
        ["score", str(job), "--profile", str(profile), "--mode", "assisted"]
    )

    assert strict.exit_code == 0, strict.output
    assert assisted.exit_code == 0, assisted.output
    assert assisted.output == strict.output, (
        f"--mode must be accepted without changing the score report:\n{assisted.output}"
    )


# ---------------------------------------------------------------------------
# Low score and unavailable outcomes (spec 04, spec 08)
# ---------------------------------------------------------------------------


def test_score_low_score_still_exits_zero(tmp_path, monkeypatch):
    profile, job = _write_fixture(tmp_path)

    def unknown_only(source_hash: str) -> JobSpec:
        return _spec(
            source_hash,
            [
                _requirement(
                    "req_k8s",
                    "Experience with Kubernetes",
                    "technical_skill",
                    "required",
                )
            ],
        )

    _install_extract(monkeypatch, _fake_for(unknown_only))

    result = _invoke(["score", str(job), "--profile", str(profile)])

    assert result.exit_code == 0, result.output
    lines = result.output.splitlines()
    assert lines[0] == "Fit score: 0.0/100 (documented coverage)", lines[0]
    assert "error:" not in result.output, result.output


def test_score_unavailable_when_no_evaluable_requirements(tmp_path, monkeypatch):
    profile, job = _write_fixture(tmp_path)
    _install_extract(monkeypatch, _fake_for(lambda source_hash: _spec(source_hash, [])))

    result = _invoke(["score", str(job), "--profile", str(profile)])

    assert result.exit_code == 0, result.output
    lines = result.output.splitlines()
    assert lines[0] == "Fit score: unavailable (no evaluable requirements)", lines[0]
    assert lines[1] == "Coverage: unavailable", lines[1]


# ---------------------------------------------------------------------------
# Failure exit mapping (spec 08 exit table)
# ---------------------------------------------------------------------------


def test_score_missing_job_source_exits_3(tmp_path, monkeypatch):
    profile, _ = _write_fixture(tmp_path)

    def must_not_extract(text, *, source_hash, settings):
        raise AssertionError("extraction must not run when ingestion fails")

    _install_extract(monkeypatch, must_not_extract)

    result = _invoke(
        ["score", str(tmp_path / "missing-job.txt"), "--profile", str(profile)]
    )

    _assert_clean_failure(result, 3)


def test_score_ai_error_exits_4(tmp_path, monkeypatch):
    profile, job = _write_fixture(tmp_path)

    def raise_ai_error(text, *, source_hash, settings):
        raise AiError("AI provider request failed")

    _install_extract(monkeypatch, raise_ai_error)

    result = _invoke(["score", str(job), "--profile", str(profile)])

    _assert_clean_failure(result, 4)


def test_score_budget_error_exits_7(tmp_path, monkeypatch):
    profile, job = _write_fixture(tmp_path)

    def raise_budget_error(text, *, source_hash, settings):
        raise BudgetError("AI request budget exhausted")

    _install_extract(monkeypatch, raise_budget_error)

    result = _invoke(["score", str(job), "--profile", str(profile)])

    _assert_clean_failure(result, 7)


def test_score_invalid_profile_exits_2(tmp_path, monkeypatch):
    profile, job = _write_fixture(tmp_path, profile_text=INVALID_PROFILE_YAML)

    def must_not_extract(text, *, source_hash, settings):
        raise AssertionError("extraction must not run when profile is invalid")

    _install_extract(monkeypatch, must_not_extract)

    result = _invoke(["score", str(job), "--profile", str(profile)])

    _assert_clean_failure(result, 2)
    assert "error:" in result.stderr, (
        f"profile error must go to stderr, got:\n{result.stderr}"
    )
    assert result.stdout.strip() == "", (
        f"profile error must not print a report to stdout, got:\n{result.stdout}"
    )


def test_score_bad_mode_env_exits_2(tmp_path, monkeypatch):
    profile, job = _write_fixture(tmp_path)

    def must_not_extract(text, *, source_hash, settings):
        raise AssertionError("extraction must not run when config is invalid")

    _install_extract(monkeypatch, must_not_extract)

    result = _invoke(
        ["score", str(job), "--profile", str(profile)],
        env=_clean_env(FIT_CV_MODE="bogus"),
    )

    _assert_clean_failure(result, 2)
    assert "FIT_CV_MODE" in result.output, result.output
    assert "bogus" in result.output, result.output
