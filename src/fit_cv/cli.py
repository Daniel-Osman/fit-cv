"""fit-cv command line shell (M1-4; contract docs/specs/08-...md).

Typer app with the five spec.md §8.1 commands as wired stubs: each resolves
configuration (CLI > env > defaults, spec.md §8.4) and prints a preview —
no pipeline logic, no file writes yet (those land in M2+). Terminal output
carries a TEXT status label on every line ([stub] / error:) so colour is
never the sole status indicator (spec.md §13). Invalid configuration exits
2 (spec.md §8.3); typer's own option errors also exit 2 and are left alone.
"""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console

from fit_cv.config import ConfigError, Settings, resolve_settings

# markup=False: labels like [stub] are literal text, never rich style tags.
console = Console(markup=False)
err_console = Console(stderr=True, markup=False)

app = typer.Typer(
    add_completion=False,
    help="fit-cv — evidence-grounded resume compiler. M1-4 shell: commands are "
    "stubs that resolve config and preview; the pipeline lands in M2+.",
)


def _resolve(**overrides) -> Settings:
    try:
        return resolve_settings(**overrides)
    except ConfigError as exc:
        err_console.print(f"error: {exc.name}={exc.value} ({exc.reason})")
        raise typer.Exit(2) from exc


def _preview(title: str, settings: Settings, extra: list[str]) -> None:
    console.print(
        f"[stub] {title} — no pipeline yet (M1-4 shell, preview only, nothing written)"
    )
    console.print(f"  mode={settings.mode}")
    console.print(f"  model={settings.model}")
    console.print(f"  profile={settings.profile}")
    console.print(f"  output={settings.output}")
    for line in extra:
        console.print(f"  {line}")


@app.command()
def init() -> None:
    """Preview workspace initialisation (writes nothing in this slice)."""
    settings = _resolve()
    _preview(
        "init",
        settings,
        [
            f"would create sample profile at: {settings.profile}",
            f"would initialise directories: {settings.profile.parent}/, {settings.output}/",
        ],
    )


@app.command()
def score(
    source: str = typer.Argument(
        ..., help="Job source: URL, local file, or '-' for stdin."
    ),
    mode: str | None = typer.Option(
        None, "--mode", help="strict (default) or assisted."
    ),
    profile: Annotated[
        Path | None,
        typer.Option("--profile", help="Career profile YAML path."),
    ] = None,
    model: str | None = typer.Option(
        None, "--model", help="Model id as provider:model."
    ),
) -> None:
    """Analyse job fit without creating a PDF (stub preview)."""
    settings = _resolve(mode=mode, model=model, profile=profile)
    _preview("score", settings, [f"source={source}"])


@app.command()
def apply(
    source: str = typer.Argument(
        ..., help="Job source: URL, local file, or '-' for stdin."
    ),
    mode: str | None = typer.Option(
        None, "--mode", help="strict (default) or assisted."
    ),
    dry_run: bool = typer.Option(
        False, "--dry-run", help="Preview without publishing artifacts."
    ),
    profile: Annotated[
        Path | None,
        typer.Option("--profile", help="Career profile YAML path."),
    ] = None,
    model: str | None = typer.Option(
        None, "--model", help="Model id as provider:model."
    ),
    max_cost: float | None = typer.Option(
        None, "--max-cost", help="Estimated cost budget in USD."
    ),
    output: Annotated[
        Path | None,
        typer.Option("--output", help="Output destination directory."),
    ] = None,
) -> None:
    """Generate and verify a resume (stub preview)."""
    settings = _resolve(
        mode=mode, model=model, profile=profile, output=output, max_cost=max_cost
    )
    _preview(
        "apply",
        settings,
        [
            f"source={source}",
            f"dry_run={dry_run}",
            f"max_cost_usd={settings.max_cost_usd}",
        ],
    )


@app.command()
def verify(
    run_dir: str = typer.Argument(..., help="Previous run directory to revalidate."),
) -> None:
    """Revalidate previous output (stub preview)."""
    settings = _resolve()
    _preview("verify", settings, [f"run_dir={run_dir}"])


@app.command()
def eval(
    live: bool = typer.Option(
        False, "--live", help="Run evaluations against a real model."
    ),
) -> None:
    """Execute the evaluation suite (stub preview)."""
    settings = _resolve()
    _preview("eval", settings, [f"live={live}"])


def main() -> None:
    app()


if __name__ == "__main__":
    main()
