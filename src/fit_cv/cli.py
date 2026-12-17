"""fit-cv command line shell (M1-4; contract docs/specs/08-...md).

Typer app with the five spec.md §8.1 commands: ``score`` is wired (M2-5:
resolve config → load profile → ingest → extract → match → report); the
other four resolve configuration (CLI > env > defaults, spec.md §8.4) and
print stub previews — no file writes yet (those land in M4). Terminal output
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
from fit_cv.ingest import IngestError, ingest_source
from fit_cv.llm import AiError, BudgetError, extract_job_requirements
from fit_cv.matching import match_requirements
from fit_cv.profile import ProfileError, load_profile

# markup=False: labels like [stub] are literal text, never rich style tags.
console = Console(markup=False)
err_console = Console(stderr=True, markup=False)

app = typer.Typer(
    add_completion=False,
    help="fit-cv — evidence-grounded resume compiler. score is wired; the "
    "other commands are stubs that resolve config and preview.",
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
    """Analyse job fit without creating a PDF."""
    settings = _resolve(mode=mode, model=model, profile=profile)
    try:
        career_profile = load_profile(settings.profile)
    except ProfileError as exc:
        err_console.print(f"error: {exc}")
        raise typer.Exit(2) from exc
    try:
        ingested = ingest_source(source)
    except IngestError as exc:
        err_console.print(f"error: {exc}")
        raise typer.Exit(3) from exc
    try:
        job_spec = extract_job_requirements(
            ingested.text,
            source_hash=ingested.source_hash,
            settings=settings,
        )
    except AiError as exc:
        err_console.print(f"error: {exc}")
        raise typer.Exit(4) from exc
    except BudgetError as exc:
        err_console.print(f"error: {exc}")
        raise typer.Exit(7) from exc

    fit = match_requirements(career_profile, job_spec)
    if fit.score is None:
        console.print(
            "Fit score: unavailable (no evaluable requirements)", soft_wrap=True
        )
    else:
        console.print(
            f"Fit score: {fit.score:.1f}/100 (documented coverage)",
            soft_wrap=True,
        )
    if fit.coverage is None:
        console.print("Coverage: unavailable", soft_wrap=True)
    else:
        console.print(f"Coverage: {fit.coverage * 100:.1f}%", soft_wrap=True)
    requirements_by_id = {
        requirement.id: requirement for requirement in job_spec.requirements
    }
    for match in fit.matches:
        description = requirements_by_id[match.requirement_id].description
        evidence = ", ".join(match.evidence_ids) if match.evidence_ids else "none"
        console.print(
            f"- [{match.status}] {description} (evidence: {evidence}) — {match.reason}",
            soft_wrap=True,
        )
    gaps = ", ".join(fit.mandatory_gaps) if fit.mandatory_gaps else "none"
    console.print(f"Mandatory gaps: {gaps}", soft_wrap=True)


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
