"""Tests for fit-cv CLI shell (M1-4; T15 bad-config probe, help surface, stubs).

Contract: docs/specs/08-pipeline-cli-config-reporting.md (CLI + config),
docs/product/source/spec.md 8.1-8.4, tasks/todo.md M1-4.
Public API under test (black-box):
    fit_cv.cli.app  invoked through typer.testing.CliRunner
"""

from __future__ import annotations

import hashlib
import json
import re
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


def _invoke(
    args: list[str],
    env: dict[str, str | None] | None = None,
    input_text: str | None = None,
):
    runner = CliRunner()
    return runner.invoke(
        _app(),
        args,
        env=env if env is not None else _clean_env(),
        input=input_text,
    )


_ANSI_SGR = re.compile(r"\x1b\[[0-9;]*m")


def _plain(text: str) -> str:
    """Strip ANSI SGR sequences so output assertions do not depend on colour."""
    return _ANSI_SGR.sub("", text)


# ---------------------------------------------------------------------------
# M4-3 fixtures and seams (spec 08; FR-10; fixture profile facts 001-003)
# ---------------------------------------------------------------------------

_REPO_ROOT = Path(__file__).resolve().parents[1]
_FIXTURE_PROFILE = _REPO_ROOT / "examples" / "profile.yaml"
_JOB_TEXT = (
    "Backend Developer at Northwind Robotics.\n"
    "Strong Python development skills are required.\n"
    "FastAPI experience is required.\n"
    "SQL experience is required.\n"
)


def _fixture_job_spec(source_hash: str):
    """JobSpec whose requirements probe-match fixture facts fact_001..fact_003."""
    from fit_cv.models import JobRequirement, JobSpec

    return JobSpec(
        title="Backend Developer",
        company="Northwind Robotics",
        source_hash=source_hash,
        requirements=[
            JobRequirement(
                id="req_001",
                description="Strong Python development skills",
                category="technical_skill",
                priority="required",
                source_quote="Strong Python development skills are required.",
            ),
            JobRequirement(
                id="req_002",
                description="FastAPI experience",
                category="technical_skill",
                priority="required",
                source_quote="FastAPI experience is required.",
            ),
            JobRequirement(
                id="req_003",
                description="SQL experience",
                category="technical_skill",
                priority="required",
                source_quote="SQL experience is required.",
            ),
        ],
    )


def _install_extract_seam(monkeypatch, *, error: Exception | None = None):
    """Monkeypatch the pipeline extraction seam and count its calls."""
    from fit_cv import pipeline

    calls: list[dict] = []

    def fake_extract(text, *, source_hash, **kwargs):
        calls.append({"text": text, "source_hash": source_hash, **kwargs})
        if error is not None:
            raise error
        return _fixture_job_spec(source_hash)

    monkeypatch.setattr(pipeline, "extract_job_requirements", fake_extract)
    return calls


def _install_rewrite_seam(monkeypatch):
    """Monkeypatch the pipeline rewrite seam (fit_cv.pipeline.llm -> fit_cv.llm)."""
    from fit_cv import pipeline
    from fit_cv.models import TailoredClaim

    calls: list[list[tuple[str, str]]] = []

    def fake_rewrite(facts, **kwargs):
        calls.append(list(facts))
        return [
            TailoredClaim(text=text, evidence_ids=[evidence_id], modified=True)
            for evidence_id, text in facts
        ]

    monkeypatch.setattr(pipeline.llm, "rewrite_claims", fake_rewrite)
    return calls


def _expected_run_dir(
    out_dir: Path, profile_path: Path, job_path: Path, title: str = "Backend Developer"
):
    profile_hash = hashlib.sha256(profile_path.read_bytes()).hexdigest()
    source_hash = hashlib.sha256(job_path.read_bytes()).hexdigest()
    slug = re.sub(r"[^a-z0-9]+", "-", title.casefold()).strip("-")[:40] or "job"
    hash8 = hashlib.sha256(f"{profile_hash}:{source_hash}".encode()).hexdigest()[:8]
    return Path(out_dir) / f"{slug}-{hash8}", profile_hash, source_hash


def _assert_nothing_published(out_dir: Path, root: Path) -> None:
    if out_dir.exists():
        entries = sorted(p.name for p in out_dir.iterdir())
        assert entries == [], f"failed apply must publish nothing, found {entries}"
    leftovers = sorted(root.rglob(".fit-cv-staging-*"))
    assert leftovers == [], f"failed apply left staging directories: {leftovers}"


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
    plain = _plain(result.output)
    for option in (
        "--mode",
        "--dry-run",
        "--profile",
        "--model",
        "--max-cost",
        "--output",
    ):
        assert option in plain, (
            f"apply --help must list option {option!r}:\n{result.output}"
        )


def test_eval_help_lists_live_option():
    result = _invoke(["eval", "--help"])

    assert result.exit_code == 0, result.output
    assert "--live" in _plain(result.output), (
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
# Apply wired end-to-end (M4-2/M4-3: FR-10 artifacts; spec 08 exit table)
# ---------------------------------------------------------------------------


def test_apply_strict_cli_publishes_six_artifacts(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    job_path = tmp_path / "job.txt"
    job_path.write_text(_JOB_TEXT, encoding="utf-8")
    out_dir = tmp_path / "out"
    calls = _install_extract_seam(monkeypatch)

    result = _invoke(
        [
            "apply",
            "job.txt",
            "--profile",
            str(_FIXTURE_PROFILE),
            "--output",
            str(out_dir),
        ],
        env=_clean_env(),
    )

    assert result.exit_code == 0, result.output
    plain = _plain(result.output)
    assert "status: verified" in plain, result.output
    run_dir, profile_hash, source_hash = _expected_run_dir(
        out_dir, _FIXTURE_PROFILE, job_path
    )
    assert str(run_dir) in plain, result.output
    assert len(calls) == 1, (
        f"strict apply must make exactly one extraction seam call, got {len(calls)}"
    )
    assert sorted(p.name for p in run_dir.iterdir()) == [
        "audit.json",
        "fit-report.md",
        "job.json",
        "resume.json",
        "resume.pdf",
        "run.json",
    ], (
        f"run dir must contain exactly the six FR-10 artifacts: {list(run_dir.iterdir())}"
    )

    run = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    assert set(run) == {
        "run_id",
        "status",
        "model",
        "duration",
        "usage",
        "estimated_cost",
    }
    assert run["run_id"] == run_dir.name
    assert run["status"] == "verified"
    assert run["model"] == "google-gla:gemini-3.5-flash-lite"
    assert run["duration"] >= 0
    assert run["usage"] == {"requests": 1}
    assert run["estimated_cost"] == 0.004

    audit = json.loads((run_dir / "audit.json").read_text(encoding="utf-8"))
    assert audit["passed"] is True
    assert audit["review_status"] == "verified"

    resume = json.loads((run_dir / "resume.json").read_text(encoding="utf-8"))
    assert resume["dropped_evidence_ids"] == []
    claim_ids = [
        evidence_id
        for claim in resume["claims"]
        for evidence_id in claim["evidence_ids"]
    ]
    assert sorted(claim_ids) == ["fact_001", "fact_002", "fact_003"]

    job = json.loads((run_dir / "job.json").read_text(encoding="utf-8"))
    assert job["profile_hash"] == profile_hash
    assert job["source_hash"] == source_hash
    assert job["profile_path"] == str(_FIXTURE_PROFILE)
    assert job["job_spec"]["title"] == "Backend Developer"
    hashes = job["artifact_hashes"]
    assert set(hashes) == {"resume.pdf", "resume.json", "audit.json", "fit-report.md"}
    for name, digest in hashes.items():
        assert digest == hashlib.sha256((run_dir / name).read_bytes()).hexdigest(), (
            f"artifact hash for {name} must recompute from the published file"
        )

    report_md = (run_dir / "fit-report.md").read_text(encoding="utf-8")
    assert "# Fit report" in report_md


def test_apply_mode_assisted_approve_reports_assisted_reviewed(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    job_path = tmp_path / "job.txt"
    job_path.write_text(_JOB_TEXT, encoding="utf-8")
    out_dir = tmp_path / "out"
    extract_calls = _install_extract_seam(monkeypatch)
    rewrite_calls = _install_rewrite_seam(monkeypatch)

    result = _invoke(
        [
            "apply",
            "job.txt",
            "--mode",
            "assisted",
            "--profile",
            str(_FIXTURE_PROFILE),
            "--output",
            str(out_dir),
        ],
        env=_clean_env(),
        input_text="y\n",
    )

    assert result.exit_code == 0, result.output
    plain = _plain(result.output)
    assert "assisted-reviewed" in plain, result.output
    assert "structurally validated + human-reviewed" in plain, result.output
    run_dir, _, _ = _expected_run_dir(out_dir, _FIXTURE_PROFILE, job_path)
    assert str(run_dir) in plain, result.output
    assert len(extract_calls) == 1
    assert len(rewrite_calls) == 1

    run = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    assert run["status"] == "assisted-reviewed"
    assert run["usage"] == {"requests": 2}
    assert run["estimated_cost"] == 0.009
    audit = json.loads((run_dir / "audit.json").read_text(encoding="utf-8"))
    assert audit["review_status"] == "assisted-reviewed"
    resume = json.loads((run_dir / "resume.json").read_text(encoding="utf-8"))
    assert resume["claims"], "approved assisted run must carry rewritten claims"
    assert all(claim["modified"] is True for claim in resume["claims"])


def test_apply_mode_assisted_decline_keeps_strict_claims_verified(
    tmp_path, monkeypatch
):
    monkeypatch.chdir(tmp_path)
    job_path = tmp_path / "job.txt"
    job_path.write_text(_JOB_TEXT, encoding="utf-8")
    out_dir = tmp_path / "out"
    _install_extract_seam(monkeypatch)
    rewrite_calls = _install_rewrite_seam(monkeypatch)

    result = _invoke(
        [
            "apply",
            "job.txt",
            "--mode",
            "assisted",
            "--profile",
            str(_FIXTURE_PROFILE),
            "--output",
            str(out_dir),
        ],
        env=_clean_env(),
        input_text="n\n",
    )

    assert result.exit_code == 0, result.output
    assert "status: verified" in result.output, result.output
    assert len(rewrite_calls) == 1, "declined rewrites were still proposed once"
    run_dir, _, _ = _expected_run_dir(out_dir, _FIXTURE_PROFILE, job_path)
    run = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    assert run["status"] == "verified"
    audit = json.loads((run_dir / "audit.json").read_text(encoding="utf-8"))
    assert audit["review_status"] == "verified"
    resume = json.loads((run_dir / "resume.json").read_text(encoding="utf-8"))
    assert resume["claims"], "declined run keeps the strict claims"
    assert all(claim["modified"] is False for claim in resume["claims"])


# ---------------------------------------------------------------------------
# Init stub (M1-4 preview; unchanged)
# ---------------------------------------------------------------------------


def test_init_stub_writes_no_files(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    result = _invoke(["init"], env=_clean_env())
    leftovers = sorted(p.name for p in tmp_path.iterdir())

    assert result.exit_code == 0, result.output
    assert leftovers == [], (
        f"init stub is preview-only and must create no files or dirs, found: {leftovers}"
    )


# ---------------------------------------------------------------------------
# M4-3 dry-run, failure exits, verify CLI (spec 08 exit table; FR-09/FR-10)
# ---------------------------------------------------------------------------


def test_apply_dry_run_previews_without_calls_or_output(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    Path("job.txt").write_text(_JOB_TEXT, encoding="utf-8")
    out_dir = tmp_path / "out"
    calls = _install_extract_seam(monkeypatch)

    result = _invoke(
        [
            "apply",
            "job.txt",
            "--dry-run",
            "--profile",
            str(_FIXTURE_PROFILE),
            "--output",
            str(out_dir),
        ],
        env=_clean_env(),
    )

    assert result.exit_code == 0, result.output
    assert calls == [], "dry-run must make zero extraction seam calls"
    assert not out_dir.exists(), "dry-run must not create the output directory"
    lowered = result.output.lower()
    assert "dry-run: no artifacts written" in lowered, result.output
    assert "stub" not in lowered, (
        f"wired apply dry-run must not be a stub preview:\n{result.output}"
    )
    for label in ("mode", "model", "profile", "output", "source"):
        assert label in lowered, f"dry-run preview must name {label}:\n{result.output}"


def test_apply_max_cost_budget_exhaustion_exits_7_before_extraction(
    tmp_path, monkeypatch
):
    monkeypatch.chdir(tmp_path)
    Path("job.txt").write_text(_JOB_TEXT, encoding="utf-8")
    out_dir = tmp_path / "out"
    calls = _install_extract_seam(monkeypatch)

    result = _invoke(
        [
            "apply",
            "job.txt",
            "--profile",
            str(_FIXTURE_PROFILE),
            "--output",
            str(out_dir),
            "--max-cost",
            "0.001",
        ],
        env=_clean_env(),
    )

    assert result.exit_code == 7, result.output
    assert calls == [], "cost guard must fire before the extraction seam is called"
    assert "error:" in result.output.lower(), result.output
    _assert_nothing_published(out_dir, tmp_path)


def test_apply_provider_failure_exits_4_and_publishes_nothing(tmp_path, monkeypatch):
    from fit_cv.llm import AiError

    monkeypatch.chdir(tmp_path)
    Path("job.txt").write_text(_JOB_TEXT, encoding="utf-8")
    out_dir = tmp_path / "out"
    calls = _install_extract_seam(
        monkeypatch, error=AiError("AI provider request failed")
    )

    result = _invoke(
        [
            "apply",
            "job.txt",
            "--profile",
            str(_FIXTURE_PROFILE),
            "--output",
            str(out_dir),
        ],
        env=_clean_env(),
    )

    assert result.exit_code == 4, result.output
    assert len(calls) == 1
    assert "error:" in result.output.lower(), result.output
    _assert_nothing_published(out_dir, tmp_path)


def test_apply_final_audit_failure_exits_5_and_preserves_output_sentinels(
    tmp_path, monkeypatch
):
    from fit_cv.pipeline import assemble_strict as real_assemble_strict

    monkeypatch.chdir(tmp_path)
    Path("job.txt").write_text(_JOB_TEXT, encoding="utf-8")
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    sentinel_file = out_dir / "prior.txt"
    sentinel_file.write_text("prior artifact sentinel", encoding="utf-8")
    sentinel_dir = out_dir / "sentinel-run"
    sentinel_dir.mkdir()
    (sentinel_dir / "note.txt").write_text("keep me", encoding="utf-8")

    def tamper_wrapper(profile, fit):
        cv = real_assemble_strict(profile, fit)
        claims = list(cv.selected_claims)
        claims[0] = claims[0].model_copy(
            update={"text": claims[0].text + " Extra fabricated wording."}
        )
        return cv.model_copy(update={"selected_claims": claims})

    monkeypatch.setattr("fit_cv.pipeline.assemble_strict", tamper_wrapper)
    calls = _install_extract_seam(monkeypatch)

    result = _invoke(
        [
            "apply",
            "job.txt",
            "--profile",
            str(_FIXTURE_PROFILE),
            "--output",
            str(out_dir),
        ],
        env=_clean_env(),
    )

    assert result.exit_code == 5, result.output
    assert len(calls) == 1
    assert "error:" in result.output.lower(), result.output
    assert sorted(p.name for p in out_dir.iterdir()) == [
        "prior.txt",
        "sentinel-run",
    ]
    assert sentinel_file.read_text(encoding="utf-8") == "prior artifact sentinel"
    assert (sentinel_dir / "note.txt").read_text(encoding="utf-8") == "keep me"
    assert sorted(out_dir.rglob(".fit-cv-staging-*")) == []


def test_apply_pdf_verification_failure_exits_6_and_preserves_output_sentinels(
    tmp_path, monkeypatch
):
    from fit_cv import render as render_module

    monkeypatch.chdir(tmp_path)
    Path("job.txt").write_text(_JOB_TEXT, encoding="utf-8")
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    sentinel_file = out_dir / "prior.txt"
    sentinel_file.write_text("prior artifact sentinel", encoding="utf-8")
    sentinel_dir = out_dir / "sentinel-run"
    sentinel_dir.mkdir()
    (sentinel_dir / "note.txt").write_text("keep me", encoding="utf-8")

    original_build = render_module.build_resume_data

    def tampering_build(profile_arg, tailored_arg):
        data = original_build(profile_arg, tailored_arg)
        data["experience"][0]["facts"][0] = "Tampered unrelated sentence."
        return data

    monkeypatch.setattr(render_module, "build_resume_data", tampering_build)
    calls = _install_extract_seam(monkeypatch)

    result = _invoke(
        [
            "apply",
            "job.txt",
            "--profile",
            str(_FIXTURE_PROFILE),
            "--output",
            str(out_dir),
        ],
        env=_clean_env(),
    )

    assert result.exit_code == 6, result.output
    assert len(calls) == 1
    assert "error:" in result.output.lower(), result.output
    assert sorted(p.name for p in out_dir.iterdir()) == [
        "prior.txt",
        "sentinel-run",
    ]
    assert sentinel_file.read_text(encoding="utf-8") == "prior artifact sentinel"
    assert (sentinel_dir / "note.txt").read_text(encoding="utf-8") == "keep me"
    assert sorted(out_dir.rglob(".fit-cv-staging-*")) == []


def _publish_run_for_verify(tmp_path, monkeypatch):
    profile_path = tmp_path / "profile.yaml"
    profile_path.write_bytes(_FIXTURE_PROFILE.read_bytes())
    monkeypatch.chdir(tmp_path)
    job_path = tmp_path / "job.txt"
    job_path.write_text(_JOB_TEXT, encoding="utf-8")
    out_dir = tmp_path / "out"
    _install_extract_seam(monkeypatch)

    result = _invoke(
        [
            "apply",
            "job.txt",
            "--profile",
            str(profile_path),
            "--output",
            str(out_dir),
        ],
        env=_clean_env(),
    )

    assert result.exit_code == 0, result.output
    run_dir, _, _ = _expected_run_dir(out_dir, profile_path, job_path)
    assert run_dir.is_dir(), f"apply must publish {run_dir}:\n{result.output}"
    return run_dir, profile_path


def test_verify_cli_revalidates_published_run_and_reports_ok(tmp_path, monkeypatch):
    run_dir, _ = _publish_run_for_verify(tmp_path, monkeypatch)

    result = _invoke(["verify", str(run_dir)], env=_clean_env())

    assert result.exit_code == 0, result.output
    plain = _plain(result.output)
    assert "verify: ok" in plain, result.output
    assert str(run_dir) in plain, result.output
    assert "verified" in plain.lower(), result.output


def test_verify_cli_detects_profile_edit_exits_5(tmp_path, monkeypatch):
    run_dir, profile_path = _publish_run_for_verify(tmp_path, monkeypatch)
    with profile_path.open("a", encoding="utf-8") as handle:
        handle.write("\n# edited after run\n")

    result = _invoke(["verify", str(run_dir)], env=_clean_env())

    assert result.exit_code == 5, result.output
    assert "error:" in result.output.lower(), result.output


def test_verify_cli_missing_run_dir_exits_2(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    missing = tmp_path / "no-such-run"

    result = _invoke(["verify", str(missing)], env=_clean_env())

    assert result.exit_code == 2, result.output
    assert "error:" in result.output.lower(), result.output


# ---------------------------------------------------------------------------
# M4 milestone round-1 FAIL regression: verify CLI must not report ok when
# job.json artifact_hashes omits a required artifact digest (spec 08 exit 5).
# ---------------------------------------------------------------------------


def test_verify_cli_rejects_manifest_missing_artifact_digest_exits_5(
    tmp_path, monkeypatch
):
    run_dir, _ = _publish_run_for_verify(tmp_path, monkeypatch)
    job_path = run_dir / "job.json"
    job = json.loads(job_path.read_text(encoding="utf-8"))
    assert job["artifact_hashes"].pop("audit.json", None) is not None, (
        "published job.json must record the audit.json digest before tampering"
    )
    job_path.write_text(
        json.dumps(job, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    result = _invoke(["verify", str(run_dir)], env=_clean_env())

    assert result.exit_code == 5, result.output
    assert "verify: ok" not in result.output, (
        f"verify must not report ok for a manifest missing a digest:\n{result.output}"
    )
    assert "error:" in result.output.lower(), result.output
    assert "audit.json" in result.output, (
        f"error output must name the missing artifact digest:\n{result.output}"
    )
