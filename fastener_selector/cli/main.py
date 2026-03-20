"""
Command-line interface entry point for fastener-selector.

Commands
--------
select          Interactive wizard – builds a SelectionRequest from prompts
                and runs the selection engine.
analyze         Load a SelectionRequest from a JSON file and run analysis.
list-materials  Print the material properties database.
list-standards  Print the registered bolt grade database.
report          Write a plain-text calculation report to file.
version         Print package version.

Usage
-----
    fastener-selector select
    fastener-selector analyze --input request.json [--output report.txt] [--top 5]
    fastener-selector list-materials
    fastener-selector list-standards
    fastener-selector report   --input request.json --output report.txt [--top 5]
    fastener-selector version
"""

from __future__ import annotations

import json
from pathlib import Path

import typer
from rich.console import Console

from fastener_selector import __version__
from fastener_selector.cli.display import (
    console,
    print_banner,
    print_candidate_detail,
    print_materials_table,
    print_result_summary,
    print_standards_table,
    print_top_candidates,
)
from fastener_selector.cli.prompts import (
    ask_application_requirements,
    ask_environment,
    ask_joint_geometry,
    ask_load_case,
)
from fastener_selector.core.exceptions import FastenerSelectorError
from fastener_selector.core.models import SelectionRequest, SelectionResult
from fastener_selector.selection.engine import SelectionEngine
from fastener_selector.selection.report import generate_text_report

# ---------------------------------------------------------------------------
# Typer application
# ---------------------------------------------------------------------------

app = typer.Typer(
    name="fastener-selector",
    help=(
        "Engineering tool for the systematic selection of bolts, screws and nuts. "
        "Based on ISO 898-1/2, ISO 3506-1, ASTM A307/A325/A490/F3125, SAE J429, "
        "ISO 9223, ISO 724, VDI 2230."
    ),
    add_completion=False,
    rich_markup_mode="rich",
)

_error_console = Console(stderr=True, style="bold red")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _load_request(path: Path) -> SelectionRequest:
    """Deserialise a JSON file into a SelectionRequest."""
    if not path.exists():
        _error_console.print(f"File not found: {path}")
        raise typer.Exit(code=1)
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        return SelectionRequest.model_validate(raw)
    except Exception as exc:  # noqa: BLE001
        _error_console.print(f"Failed to parse SelectionRequest from {path}: {exc}")
        raise typer.Exit(code=1) from exc


def _run_engine(request: SelectionRequest) -> SelectionResult:
    """Execute the selection engine and handle top-level exceptions."""
    try:
        engine = SelectionEngine()
        return engine.select(request)
    except FastenerSelectorError as exc:
        _error_console.print(f"Selection error: {exc}")
        raise typer.Exit(code=2) from exc
    except Exception as exc:  # noqa: BLE001
        _error_console.print(f"Unexpected error: {exc}")
        raise typer.Exit(code=2) from exc


# ---------------------------------------------------------------------------
# Command: version
# ---------------------------------------------------------------------------

@app.command("version")
def cmd_version() -> None:
    """Print package version and exit."""
    typer.echo(f"fastener-selector {__version__}")


# ---------------------------------------------------------------------------
# Command: list-materials
# ---------------------------------------------------------------------------

@app.command("list-materials")
def cmd_list_materials() -> None:
    """Display the material properties database."""
    print_banner()
    print_materials_table()


# ---------------------------------------------------------------------------
# Command: list-standards
# ---------------------------------------------------------------------------

@app.command("list-standards")
def cmd_list_standards() -> None:
    """Display all registered bolt grade data."""
    print_banner()
    print_standards_table()


# ---------------------------------------------------------------------------
# Command: select (interactive wizard)
# ---------------------------------------------------------------------------

@app.command("select")
def cmd_select(
    top: int = typer.Option(5, "--top", "-n", help="Number of top candidates to display."),
    detail: bool = typer.Option(False, "--detail", "-d", help="Print full detail for top-1 candidate."),
    output: Path | None = typer.Option(
        None, "--output", "-o",
        help="Write plain-text calculation report to this file.",
    ),
    save_request: Path | None = typer.Option(
        None, "--save-request",
        help="Save the assembled SelectionRequest as JSON (for re-use with 'analyze').",
    ),
) -> None:
    """
    Interactive selection wizard.

    Guides the user through load, environment, geometry and preference inputs,
    then runs the selection engine and displays the ranked candidates.
    """
    print_banner()
    console.print("\nThis wizard will guide you through the fastener selection process.")
    console.print("Press [bold]Ctrl-C[/bold] at any time to abort.\n")

    try:
        load_case    = ask_load_case()
        environment  = ask_environment()
        joint_geom   = ask_joint_geometry()
        app_reqs     = ask_application_requirements()
    except (KeyboardInterrupt, typer.Abort):
        console.print("\nAborted by user.")
        raise typer.Exit(0) from None

    request = SelectionRequest(
        load_case=load_case,
        environment=environment,
        joint_geometry=joint_geom,
        application_requirements=app_reqs,
    )

    if save_request:
        _write_json(request, save_request)
        console.print(f"SelectionRequest saved to [cyan]{save_request}[/cyan]")

    console.print("\n[bold]Running selection engine ...[/bold]")
    result = _run_engine(request)

    print_result_summary(result)
    print_top_candidates(result, top_n=top)

    if detail:
        qualified = [c for c in result.candidates if c.is_qualified]
        if qualified:
            print_candidate_detail(qualified[0])

    if output:
        _write_report(result, output, top)


# ---------------------------------------------------------------------------
# Command: analyze (JSON input)
# ---------------------------------------------------------------------------

@app.command("analyze")
def cmd_analyze(
    input_file: Path = typer.Option(
        ..., "--input", "-i",
        help="Path to a JSON file containing a serialised SelectionRequest.",
    ),
    top: int = typer.Option(5, "--top", "-n", help="Number of top candidates to display."),
    detail: bool = typer.Option(False, "--detail", "-d", help="Print full detail for top-1 candidate."),
    output: Path | None = typer.Option(
        None, "--output", "-o",
        help="Write plain-text calculation report to this file.",
    ),
) -> None:
    """
    Run selection analysis from a JSON SelectionRequest file.

    The JSON file should conform to the SelectionRequest schema.
    Use the --save-request option of the 'select' command to produce a valid input file.

    Example
    -------
        fastener-selector analyze --input my_joint.json --output my_report.txt
    """
    print_banner()
    request = _load_request(input_file)
    console.print(f"\nLoaded SelectionRequest from [cyan]{input_file}[/cyan]")
    console.print("[bold]Running selection engine ...[/bold]")

    result = _run_engine(request)

    print_result_summary(result)
    print_top_candidates(result, top_n=top)

    if detail:
        qualified = [c for c in result.candidates if c.is_qualified]
        if qualified:
            print_candidate_detail(qualified[0])

    if output:
        _write_report(result, output, top)


# ---------------------------------------------------------------------------
# Command: report
# ---------------------------------------------------------------------------

@app.command("report")
def cmd_report(
    input_file: Path = typer.Option(
        ..., "--input", "-i",
        help="Path to a JSON file containing a serialised SelectionRequest.",
    ),
    output_file: Path = typer.Option(
        ..., "--output", "-o",
        help="Path for the output plain-text calculation report.",
    ),
    top: int = typer.Option(5, "--top", "-n", help="Number of top candidates to include in report."),
) -> None:
    """
    Generate a plain-text engineering calculation report from a JSON SelectionRequest.

    This command performs the analysis silently and writes only the report file.
    Suitable for scripting and automated pipelines.
    """
    request = _load_request(input_file)
    result  = _run_engine(request)
    _write_report(result, output_file, top)
    typer.echo(f"Report written to: {output_file}")


# ---------------------------------------------------------------------------
# Private I/O helpers
# ---------------------------------------------------------------------------

def _write_report(result: SelectionResult, path: Path, top_n: int) -> None:
    """Generate a plain-text report and write it to *path*."""
    text = generate_text_report(result, top_n=top_n)
    try:
        path.write_text(text, encoding="utf-8")
        console.print(f"Calculation report written to [cyan]{path}[/cyan]")
    except OSError as exc:
        _error_console.print(f"Failed to write report: {exc}")
        raise typer.Exit(code=1) from exc


def _write_json(obj: SelectionRequest, path: Path) -> None:
    """Serialise a Pydantic model to JSON."""
    try:
        path.write_text(obj.model_dump_json(indent=2), encoding="utf-8")
    except OSError as exc:
        _error_console.print(f"Failed to save JSON: {exc}")
        raise typer.Exit(code=1) from exc


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main() -> None:
    """Package entry point used by pyproject.toml console_scripts."""
    app()


if __name__ == "__main__":
    main()
