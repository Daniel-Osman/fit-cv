"""Tests for fit-cv CLI shell (M1-4; T15 bad-config probe, help surface, stubs).

Contract: docs/specs/08-pipeline-cli-config-reporting.md (CLI + config),
docs/product/source/spec.md 8.1-8.4, tasks/todo.md M1-4.
Public API under test (black-box):
    fit_cv.cli.app  invoked through typer.testing.CliRunner
"""

from __future__ import annotations

from pathlib import Path

from typer.testing import CliRunner

# Every config key from spec.md 8.4; None removes ambient values so tests
# never depend on the developer's shell environment.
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


def _app():
    """Import the locked public CLI lazily so every test reports the same surface."""
    from fit_cv.cli import app

    return app


def _clean_env(**overrides: str | None) -> dict[str, str | None]:
    env: dict[str, str | None] = {key: None for key in _CONFIG_KEYS}
    env.update(overrides)
    return env


def _invoke(args: list[str], env: dict[str, str | None] | None = None):
    runner = CliRunner()
    return runner.invoke(_app(), args, env=env if env is not None else _clean_env())


# ---------------------------------------------------------------------------
# Help surface (spec.md 8.1, 8.2)
# ---------------------------------------------------------------------------


def test_help_lists_all_five_commands():
    result = _invoke(["--help"])

    assert result.exit_code == 0, result.output
    for command in ("init", "score", "apply", "verify", "eval"):
        assert command in result.output, (
            f"--help must list command {command!r}:\n{result.output}"
        )


def test_score_help_does_not_call_itself_a_stub():
    result = _invoke(["score", "--help"])

    assert result.exit_code == 0, result.output
    assert "stub" not in result.output.lower(), (
        f"score is wired (M2-5); help must not say 'stub':\n{result.output}"
    )


def test_apply_help_lists_all_options():
    result = _invoke(["apply", "--help"])

    assert result.exit_code == 0, result.output
    for option in (
        "--mode",
        "--dry-run",
        "--profile",
        "--model",
        "--max-cost",
        "--output",
    ):
        assert option in result.output, (
            f"apply --help must list option {option!r}:\n{result.output}"
        )


def test_eval_help_lists_live_option():
    result = _invoke(["eval", "--help"])

    assert result.exit_code == 0, result.output
    assert "--live" in result.output, (
        f"eval --help must list option '--live':\n{result.output}"
    )


# ---------------------------------------------------------------------------
# Bad config probe (spec.md 8.3: invalid configuration exits 2)
# ---------------------------------------------------------------------------


def test_bad_config_mode_env_exits_2():
    result = _invoke(
        ["apply", "job.txt"],
        env=_clean_env(FIT_CV_MODE="bogus"),
    )

    assert result.exit_code == 2, (
        f"invalid FIT_CV_MODE must exit 2, got {result.exit_code}:\n{result.output}"
    )
    assert "FIT_CV_MODE" in result.output, (
        f"error output must name FIT_CV_MODE:\n{result.output}"
    )
    assert "bogus" in result.output, (
        f"error output must name the rejected value 'bogus':\n{result.output}"
    )


# ---------------------------------------------------------------------------
# Preview stubs (M1-4: wired stubs / no-op previews)
# ---------------------------------------------------------------------------


def test_apply_default_stub_previews_strict_mode(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    Path("job.txt").write_text("fictional job description\n", encoding="utf-8")
    result = _invoke(["apply", "job.txt"], env=_clean_env())

    assert result.exit_code == 0, result.output
    assert "stub" in result.output.lower(), (
        f"preview output must carry a stub/preview label:\n{result.output}"
    )
    assert "strict" in result.output, (
        f"default apply must resolve mode 'strict':\n{result.output}"
    )


def test_apply_mode_assisted_stub_reports_assisted(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    Path("job.txt").write_text("fictional job description\n", encoding="utf-8")
    result = _invoke(
        ["apply", "job.txt", "--mode", "assisted"],
        env=_clean_env(),
    )

    assert result.exit_code == 0, result.output
    assert "assisted" in result.output, (
        f"apply --mode assisted must resolve mode 'assisted':\n{result.output}"
    )


def test_init_stub_writes_no_files(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    result = _invoke(["init"], env=_clean_env())
    leftovers = sorted(p.name for p in tmp_path.iterdir())

    assert result.exit_code == 0, result.output
    assert leftovers == [], (
        f"init stub is preview-only and must create no files or dirs, found: {leftovers}"
    )
