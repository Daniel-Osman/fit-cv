"""Tests for the GitHub Actions CI contract (M5-2; spec 08; tasks/todo.md M5-2).

The workflow is locked as plain text: no YAML dependency is added. Contract:
.github/workflows/ci.yml runs the offline suite on ubuntu-latest and
windows-latest with no secret references and the local mirror commands.
"""

from __future__ import annotations

import re
from pathlib import Path


def _workflow_path() -> Path:
    return Path(__file__).parents[1] / ".github" / "workflows" / "ci.yml"


def _workflow_text() -> str:
    path = _workflow_path()
    assert path.is_file(), (
        f"CI workflow missing at {path}; M5-2 requires .github/workflows/ci.yml"
    )
    return path.read_text(encoding="utf-8")


def test_workflow_file_exists() -> None:
    path = _workflow_path()
    assert path.is_file(), (
        f"CI workflow missing at {path}; M5-2 requires .github/workflows/ci.yml"
    )


def test_workflow_runs_on_both_operating_systems() -> None:
    text = _workflow_text()
    assert "ubuntu-latest" in text, "workflow must include an ubuntu-latest runner"
    assert "windows-latest" in text, "workflow must include a windows-latest runner"


def test_workflow_has_no_secret_references() -> None:
    text = _workflow_text()
    assert "secrets." not in text, "workflow must not reference repository secrets"
    assert "GEMINI_API_KEY" not in text, "workflow must not reference GEMINI_API_KEY"


def test_workflow_runs_local_mirror_commands() -> None:
    text = _workflow_text()
    assert "uv run pytest -q" in text, "workflow must run `uv run pytest -q`"
    assert "uv run ruff check ." in text, "workflow must run `uv run ruff check .`"
    assert "uv run ruff format --check ." in text, (
        "workflow must run `uv run ruff format --check .`"
    )


def test_workflow_sets_pythonutf8_to_1() -> None:
    text = _workflow_text()
    assert re.search(r"""(?m)^\s*PYTHONUTF8:\s*(?:"1"|'1'|1)\s*(?:#.*)?$""", text), (
        "workflow must set PYTHONUTF8 to 1"
    )


def test_workflow_checks_out_and_syncs_with_uv_frozen() -> None:
    text = _workflow_text()
    assert "checkout" in text, "workflow must check out the repository"
    assert "setup-uv" in text, "workflow must install uv via setup-uv"
    assert "uv sync --frozen" in text, "workflow must run `uv sync --frozen`"


def test_workflow_triggers_on_push_and_pull_request() -> None:
    text = _workflow_text()
    assert "push" in text, "workflow must trigger on push"
    assert "pull_request" in text, "workflow must trigger on pull_request"
