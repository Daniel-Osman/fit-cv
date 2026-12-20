"""Tests for the PyPI publish workflow contract (publish prep, gated).

The workflow is pinned as plain text: no YAML dependency is added.
Contract: .github/workflows/publish.yml fires only on version tags,
grants OIDC `id-token: write` at job level under the `pypi`
environment, builds with uv, and publishes via trusted publishing
with no secret references anywhere.
"""

from __future__ import annotations

import re
from pathlib import Path


def _workflow_path() -> Path:
    return Path(__file__).parents[1] / ".github" / "workflows" / "publish.yml"


def _workflow_text() -> str:
    path = _workflow_path()
    assert path.is_file(), (
        f"publish workflow missing at {path}; publish prep requires "
        ".github/workflows/publish.yml"
    )
    return path.read_text(encoding="utf-8")


def test_workflow_file_exists() -> None:
    path = _workflow_path()
    assert path.is_file(), (
        f"publish workflow missing at {path}; publish prep requires "
        ".github/workflows/publish.yml"
    )


def test_workflow_triggers_only_on_version_tags() -> None:
    text = _workflow_text()
    assert "push:" in text, "workflow must trigger on push"
    assert "tags:" in text, "workflow must trigger on tags"
    assert '"v*.*.*"' in text, "workflow must pin the v*.*.* version-tag pattern"
    assert "branches:" not in text, "workflow must not fire on branch pushes"


def test_job_grants_oidc_id_token_write() -> None:
    text = _workflow_text()
    assert re.search(r"(?m)^\s+id-token:\s*write\s*$", text), (
        "job must grant `id-token: write` for trusted publishing"
    )
    assert not re.search(r"(?m)^permissions:\s*$", text), (
        "permissions must be job-level, not workflow-level"
    )


def test_job_uses_pypi_environment() -> None:
    text = _workflow_text()
    assert "environment: pypi" in text, "job must run in the pypi environment"


def test_workflow_uses_trusted_publishing_action() -> None:
    text = _workflow_text()
    assert "pypa/gh-action-pypi-publish@release/v1" in text, (
        "workflow must publish via pypa/gh-action-pypi-publish@release/v1"
    )
    assert "packages-dir: dist" in text, "publish step must read artifacts from dist/"


def test_workflow_builds_artifacts_before_publishing() -> None:
    text = _workflow_text()
    assert "uv build --clear" in text, "workflow must build artifacts with uv build"
    assert text.index("uv build --clear") < text.index("gh-action-pypi-publish"), (
        "build step must run before the publish step"
    )


def test_workflow_has_no_secret_references() -> None:
    text = _workflow_text()
    assert "secrets." not in text, "workflow must not reference repository secrets"
    assert "GEMINI_API_KEY" not in text, "workflow must not reference GEMINI_API_KEY"


def test_workflow_mirrors_ci_runner_and_actions() -> None:
    text = _workflow_text()
    assert "ubuntu-latest" in text, "workflow must run on ubuntu-latest"
    assert "actions/checkout@v4" in text, "workflow must check out via checkout@v4"
    assert "astral-sh/setup-uv@v3" in text, "workflow must install uv via setup-uv@v3"
