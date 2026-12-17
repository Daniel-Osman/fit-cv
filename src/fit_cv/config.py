"""fit-cv configuration (spec.md §8.4; contract docs/specs/08-...md).

Centralised Settings with precedence CLI argument > environment variable >
application default for every §8.4 key. Invalid values raise ConfigError
carrying the source name (env var or CLI option) and the rejected value;
the CLI layer maps that to exit 2 (spec.md §8.3). Nothing here reads
credentials — GEMINI_API_KEY is the provider layer's concern (M2+).
"""

from __future__ import annotations

import math
import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

MODES = ("strict", "assisted")

DEFAULT_MODEL = "google-gla:gemini-3.5-flash-lite"
DEFAULT_PROFILE = Path("data/profile.yaml")
DEFAULT_OUTPUT = Path("output")
DEFAULT_MODE = "strict"
DEFAULT_MAX_REQUESTS = 3
DEFAULT_MAX_RETRIES = 1
DEFAULT_TIMEOUT_SECONDS = 30
DEFAULT_MAX_COST_USD = 0.05


class ConfigError(ValueError):
    """A configuration value (env var or CLI option) is invalid."""

    def __init__(self, name: str, value: Any, reason: str) -> None:
        self.name = name
        self.value = value
        self.reason = reason
        super().__init__(f"invalid configuration {name}={value!r}: {reason}")


@dataclass(frozen=True)
class Settings:
    model: str
    profile: Path
    output: Path
    mode: str
    max_requests: int
    max_retries: int
    timeout_seconds: int
    max_cost_usd: float


def _pick(
    cli_value: Any, cli_name: str, env: Mapping[str, str], env_name: str, default: Any
):
    if cli_value is not None:
        return cli_value, cli_name
    if env_name in env:
        return env[env_name], env_name
    return default, env_name


def _as_nonempty_text(value: Any, name: str) -> str:
    text = str(value).strip()
    if not text:
        raise ConfigError(name, value, "must not be empty")
    return text


def _as_positive_int(value: Any, name: str) -> int:
    try:
        number = int(str(value), 10) if isinstance(value, str) else int(value)
    except (TypeError, ValueError):
        raise ConfigError(name, value, "must be a positive integer") from None
    if isinstance(value, bool) or number <= 0:
        raise ConfigError(name, value, "must be a positive integer")
    return number


def resolve_settings(
    *,
    mode: str | None = None,
    model: str | None = None,
    profile: str | Path | None = None,
    output: str | Path | None = None,
    max_cost: float | None = None,
    env: Mapping[str, str] | None = None,
) -> Settings:
    """Resolve Settings with precedence CLI > environment > defaults (§8.4)."""
    environ = os.environ if env is None else env

    raw_mode, mode_name = _pick(mode, "--mode", environ, "FIT_CV_MODE", DEFAULT_MODE)
    resolved_mode = _as_nonempty_text(raw_mode, mode_name)
    if resolved_mode not in MODES:
        raise ConfigError(mode_name, raw_mode, f"expected one of: {', '.join(MODES)}")

    raw_model, model_name = _pick(
        model, "--model", environ, "FIT_CV_MODEL", DEFAULT_MODEL
    )
    resolved_model = _as_nonempty_text(raw_model, model_name)

    raw_profile, profile_name = _pick(
        profile, "--profile", environ, "FIT_CV_PROFILE", DEFAULT_PROFILE
    )
    resolved_profile = Path(_as_nonempty_text(raw_profile, profile_name))

    raw_output, output_name = _pick(
        output, "--output", environ, "FIT_CV_OUTPUT", DEFAULT_OUTPUT
    )
    resolved_output = Path(_as_nonempty_text(raw_output, output_name))

    raw_requests, requests_name = _pick(
        None, "--max-requests", environ, "FIT_CV_MAX_REQUESTS", DEFAULT_MAX_REQUESTS
    )
    raw_retries, retries_name = _pick(
        None, "--max-retries", environ, "FIT_CV_MAX_RETRIES", DEFAULT_MAX_RETRIES
    )
    raw_timeout, timeout_name = _pick(
        None, "--timeout", environ, "FIT_CV_TIMEOUT_SECONDS", DEFAULT_TIMEOUT_SECONDS
    )

    raw_cost, cost_name = _pick(
        max_cost, "--max-cost", environ, "FIT_CV_MAX_COST_USD", DEFAULT_MAX_COST_USD
    )
    try:
        resolved_cost = float(raw_cost)
    except (TypeError, ValueError):
        raise ConfigError(cost_name, raw_cost, "must be a number >= 0") from None
    if not math.isfinite(resolved_cost) or resolved_cost < 0:
        raise ConfigError(cost_name, raw_cost, "must be a number >= 0")

    return Settings(
        model=resolved_model,
        profile=resolved_profile,
        output=resolved_output,
        mode=resolved_mode,
        max_requests=_as_positive_int(raw_requests, requests_name),
        max_retries=_as_positive_int(raw_retries, retries_name),
        timeout_seconds=_as_positive_int(raw_timeout, timeout_name),
        max_cost_usd=resolved_cost,
    )
