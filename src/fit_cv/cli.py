"""fit-cv command line shell (M1-4 + M2-5 + M4-3; contract
docs/specs/08-...md).

Typer app with the five spec.md §8.1 commands: ``score`` is wired (M2-5:
resolve config → load profile → ingest → extract → match → report),
``apply`` and ``verify`` are wired (M4-3: pipeline sequences the stages,
this module only resolves config, maps typed errors to spec 08 exits
0-7, prompts the assisted approver, and prints status lines), ``eval``
is wired (M5-1: offline fake suite by default, ``--live`` only with
``GEMINI_API_KEY`` in the environment), and ``init`` remains a preview
stub resolving configuration
(CLI > env > defaults, spec.md §8.4). Terminal output carries a TEXT
status label on every line ([stub] / error:) so colour is never the
sole status indicator (spec.md §13). Invalid configuration exits 2
(spec.md §8.3); typer's own option errors also exit 2 and are left alone.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Annotated

import typer
import typst
from rich.console import Console

from fit_cv.config import ConfigError, Settings, resolve_settings
from fit_cv.eval import default_fixtures_dir, run_eval
from fit_cv.ingest import IngestError, ingest_source
from fit_cv.llm import AiError, BudgetError, extract_job_requirements
from fit_cv.matching import match_requirements
from fit_cv.pipeline import (
    AssistedAuditError,
    PipelineAuditError,
    RunDirError,
    RunHashMismatchError,
    run_apply,
    verify_run_dir,
)
from fit_cv.profile import ProfileError, load_profile
from fit_cv.render import PdfVerificationError, RenderOverflowError

# markup=False: labels like [stub] are literal text, never rich style tags.
console = Console(markup=False)
err_console = Console(stderr=True, markup=False)

app = typer.Typer(
    add_completion=False,
    help="fit-cv — evidence-grounded resume compiler. score, apply and "
    "verify are wired; init and eval are config-resolving previews.",
)


def _resolve(**overrides) -> Settings:
    try:
        return resolve_settings(**overrides)
    except ConfigError as exc:
        err_console.print(f"error: {exc.name}={exc.value} ({exc.reason})")
        raise typer.Exit(2) from exc


def _preview(title: str, settings: Settings, extra: list[str]) -> None:
    console.print(f"[stub] {title} — preview only, nothing written")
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


def _terminal_approver(pairs) -> bool:
    """CLI assisted approver: show each pair, default No, never auto-approve."""
    for original, proposed in pairs:
        console.print(f"original: {original.text}", soft_wrap=True)
        console.print(f"proposed: {proposed.text}", soft_wrap=True)
    try:
        return typer.confirm("Approve assisted rewrites?", default=False)
    except typer.Abort:
        return False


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
    """Generate and verify a resume, publishing one isolated run directory."""
    settings = _resolve(
        mode=mode, model=model, profile=profile, output=output, max_cost=max_cost
    )
    try:
        career_profile = load_profile(settings.profile)
    except ProfileError as exc:
        err_console.print(f"error: {exc}")
        raise typer.Exit(2) from exc
    if dry_run:
        console.print("dry-run: no artifacts written")
        console.print(f"  mode={settings.mode}")
        console.print(f"  model={settings.model}")
        console.print(f"  profile={settings.profile}")
        console.print(f"  output={settings.output}")
        console.print(f"  source={source}")
        return
    try:
        result = run_apply(
            career_profile,
            source,
            mode=settings.mode,
            approver=_terminal_approver if settings.mode == "assisted" else None,
            settings=settings,
            output_dir=settings.output,
            profile_path=settings.profile,
        )
    except BudgetError as exc:
        err_console.print(f"error: {exc}")
        raise typer.Exit(7) from exc
    except AiError as exc:
        err_console.print(f"error: {exc}")
        raise typer.Exit(4) from exc
    except (PipelineAuditError, AssistedAuditError) as exc:
        err_console.print(f"error: {exc}")
        raise typer.Exit(5) from exc
    except (RenderOverflowError, PdfVerificationError, typst.TypstError) as exc:
        err_console.print(f"error: {exc}")
        raise typer.Exit(6) from exc
    except IngestError as exc:
        err_console.print(f"error: {exc}")
        raise typer.Exit(3) from exc
    except ProfileError as exc:
        err_console.print(f"error: {exc}")
        raise typer.Exit(2) from exc
    except Exception:  # noqa: BLE001 - exit 1 is the spec-08 catch-all
        err_console.print("error: unexpected application error")
        raise typer.Exit(1) from None
    console.print(f"run: {result.run_dir}", soft_wrap=True)
    if result.report.status == "assisted-reviewed":
        console.print(
            "status: assisted-reviewed (structurally validated + human-reviewed)",
            soft_wrap=True,
        )
    else:
        console.print(f"status: {result.report.status}", soft_wrap=True)


@app.command()
def verify(
    run_dir: str = typer.Argument(..., help="Previous run directory to revalidate."),
) -> None:
    """Revalidate a previous run directory against its stored hashes."""
    _resolve()
    try:
        report = verify_run_dir(run_dir)
    except RunDirError as exc:
        err_console.print(f"error: {exc}")
        raise typer.Exit(2) from exc
    except RunHashMismatchError as exc:
        err_console.print(f"error: {exc}")
        raise typer.Exit(5) from exc
    except PdfVerificationError as exc:
        err_console.print(f"error: {exc}")
        raise typer.Exit(6) from exc
    except ProfileError as exc:
        err_console.print(f"error: {exc}")
        raise typer.Exit(2) from exc
    console.print(f"verify: ok {run_dir}", soft_wrap=True)
    if report.status == "assisted-reviewed":
        console.print(
            "status: assisted-reviewed (structurally validated + human-reviewed)",
            soft_wrap=True,
        )
    else:
        console.print(f"status: {report.status}", soft_wrap=True)


@app.command()
def eval(
    live: bool = typer.Option(
        False, "--live", help="Run evaluations against a real model."
    ),
) -> None:
    """Execute the evaluation suite."""
    settings = _resolve()
    if live and not os.environ.get("GEMINI_API_KEY"):
        err_console.print(
            "error: --live requires GEMINI_API_KEY in the environment; "
            "set GEMINI_API_KEY or run `fit-cv eval` offline"
        )
        raise typer.Exit(2)
    try:
        career_profile = load_profile(settings.profile)
    except ProfileError as exc:
        err_console.print(f"error: {exc}")
        raise typer.Exit(2) from exc
    try:
        results = list(
            run_eval(
                career_profile,
                default_fixtures_dir(),
                live=live,
                settings=settings,
            )
        )
    except BudgetError as exc:
        err_console.print(f"error: {exc}")
        raise typer.Exit(7) from exc
    except AiError as exc:
        err_console.print(f"error: {exc}")
        raise typer.Exit(4) from exc
    passed_count = 0
    adversarial_passed = 0
    for result in results:
        verdict = "PASS" if result.passed else "FAIL"
        if result.passed:
            passed_count += 1
        if result.case == "injection" and result.passed:
            adversarial_passed += 1
        console.print(
            f"eval: {result.case} {verdict} fit={result.fit:.1f} "
            f"coverage={result.coverage:.3f} time={result.elapsed:.3f}s",
            soft_wrap=True,
        )
    console.print(
        f"eval: {passed_count}/{len(results)} passed "
        f"(adversarial {adversarial_passed}/1)",
        soft_wrap=True,
    )
    if passed_count != len(results):
        raise typer.Exit(1)


def main() -> None:
    app()


if __name__ == "__main__":
    main()
