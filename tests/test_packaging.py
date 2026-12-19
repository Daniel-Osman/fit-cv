"""Tests for bundled eval fixtures (RC R2-fix; wheel-install smoke).

Contract: the installed wheel must run `fit-cv eval` without a repo
checkout, so the five eval fixtures ship inside the package at
`fit_cv/eval_fixtures/` (byte-identical copies of
`tests/fixtures/eval/`), and `default_fixtures_dir()` prefers the
packaged dir over the historical repo-layout fallback.
"""

from __future__ import annotations

from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]
_REPO_FIXTURES = _REPO_ROOT / "tests" / "fixtures" / "eval"
_FIXTURE_NAMES = (
    "high_match.txt",
    "partial_match.txt",
    "low_match.txt",
    "mandatory_gap.txt",
    "injection.txt",
)


def _packaged_dir() -> Path:
    from fit_cv import eval as eval_module

    return Path(eval_module.__file__).parent / "eval_fixtures"


def test_packaged_fixtures_dir_exists_with_all_five_files():
    packaged = _packaged_dir()
    assert packaged.is_dir(), f"packaged fixtures dir missing: {packaged}"
    for name in _FIXTURE_NAMES:
        assert (packaged / name).is_file(), f"packaged fixture missing: {name}"


def test_packaged_fixtures_byte_identical_to_repo_twins():
    packaged = _packaged_dir()
    for name in _FIXTURE_NAMES:
        assert (packaged / name).read_bytes() == (_REPO_FIXTURES / name).read_bytes(), (
            f"packaged fixture differs from repo twin: {name}"
        )


def test_default_fixtures_dir_returns_packaged_when_env_unset(monkeypatch):
    from fit_cv.eval import default_fixtures_dir

    monkeypatch.delenv("FIT_CV_EVAL_FIXTURES_DIR", raising=False)
    assert default_fixtures_dir().resolve() == _packaged_dir().resolve()


def test_default_fixtures_dir_env_override_still_wins(monkeypatch, tmp_path):
    from fit_cv.eval import default_fixtures_dir

    monkeypatch.setenv("FIT_CV_EVAL_FIXTURES_DIR", str(tmp_path))
    assert default_fixtures_dir() == tmp_path
