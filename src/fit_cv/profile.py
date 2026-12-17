"""Career-profile loader (contract docs/specs/01-profile-loader.md).

Reads a YAML profile with the safe parser, validates it against the strict
CareerProfile model, and raises ProfileError (a ValueError) naming the
offending id/field for every failure: unreadable file, unsafe/invalid YAML,
schema violations, duplicate ids, unresolved skill references, bad dates.
Read-only: the profile file is never written. Exit-code mapping (2) is the
CLI layer (M1-4), not this module.
"""

from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import ValidationError

from fit_cv.models import CareerProfile


class ProfileError(ValueError):
    """A profile file could not be read, parsed, or validated."""


def _format_errors(exc: ValidationError) -> str:
    parts = []
    for err in exc.errors():
        loc = ".".join(str(part) for part in err["loc"]) or "<root>"
        parts.append(f"{loc}: {err['msg']} (input={err.get('input')!r})")
    return "; ".join(parts)


def load_profile(path: str | Path) -> CareerProfile:
    """Load and validate the career profile at *path*; raise ProfileError on any failure."""
    profile_path = Path(path)
    try:
        text = profile_path.read_text(encoding="utf-8")
    except OSError as exc:
        raise ProfileError(f"cannot read profile file {profile_path}: {exc}") from exc
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        raise ProfileError(
            f"invalid YAML in profile file {profile_path}: {exc}"
        ) from exc
    if not isinstance(data, dict):
        raise ProfileError(
            f"invalid profile {profile_path}: top level must be a mapping, "
            f"got {type(data).__name__}"
        )
    try:
        return CareerProfile.model_validate(data)
    except ValidationError as exc:
        raise ProfileError(
            f"invalid profile {profile_path}: {_format_errors(exc)}"
        ) from exc
