"""
Rich-based terminal display utilities.
"""

from __future__ import annotations

from rich import box
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from fastener_selector.core.models import FastenerCandidate, SelectionResult

console = Console()


def print_banner() -> None:
    """Print the application banner."""
    banner = Text()
    banner.append("FASTENER SELECTOR\n", style="bold white")
    banner.append("Engineering tool for systematic selection of bolts, screws and nuts\n", style="dim")
    banner.append("Based on ISO 898-1/2, ASTM A307/A325/A490/F3125, SAE J429, VDI 2230", style="dim italic")
    console.print(Panel(banner, border_style="blue", padding=(1, 2)))


def print_result_summary(result: SelectionResult) -> None:
    """Print a summary table of the selection result."""
    console.print()
    console.print("[bold]Selection Process Summary[/bold]", style="underline")
    console.print(f"  Candidates evaluated  : [cyan]{result.total_candidates_evaluated}[/cyan]")
    console.print(f"  Qualified candidates  : [green]{result.total_qualified}[/green]")
    console.print(f"  Governing failure mode: [yellow]{result.governing_failure_mode}[/yellow]")
    for note in result.notes:
        console.print(f"  [dim]{note}[/dim]")
    console.print()


def print_top_candidates(result: SelectionResult, top_n: int = 5) -> None:
    """Render a ranked table of top qualified candidates."""
    qualified = [c for c in result.candidates if c.is_qualified]
    if not qualified:
        console.print("[red bold]No qualified candidates found.[/red bold]")
        console.print(
            "Review the design inputs: increase number of fasteners, "
            "reduce required safety factor, or relax diameter constraints."
        )
        return

    table = Table(
        title=f"Top {min(top_n, len(qualified))} Qualified Fastener Candidates",
        box=box.SIMPLE_HEAD,
        show_lines=True,
        header_style="bold blue",
    )
    table.add_column("Rank",          style="bold",   justify="center", width=5)
    table.add_column("Designation",   style="cyan",   justify="left",  width=32)
    table.add_column("Standard",      justify="center", width=7)
    table.add_column("Grade",         justify="center", width=8)
    table.add_column("d [mm]",        justify="right",  width=8)
    table.add_column("L [mm]",        justify="right",  width=8)
    table.add_column("Ft cap [N]",    justify="right",  width=12)
    table.add_column("Fv cap [N]",    justify="right",  width=12)
    table.add_column("UC (gov.)",     justify="right",  width=10)
    table.add_column("MA [N.m]",      justify="right",  width=10)
    table.add_column("Cost idx",      justify="right",  width=9)

    for rank, cand in enumerate(qualified[:top_n], start=1):
        uc_color = "green" if cand.utilization_ratio <= 0.75 else (
            "yellow" if cand.utilization_ratio <= 0.95 else "orange3"
        )
        table.add_row(
            str(rank),
            cand.designation,
            cand.standard,
            cand.grade,
            f"{cand.nominal_diameter_mm:.0f}",
            f"{cand.length_mm:.0f}",
            f"{cand.tensile_capacity_N:>10,.0f}",
            f"{cand.shear_capacity_N:>10,.0f}",
            f"[{uc_color}]{cand.utilization_ratio:.3f}[/{uc_color}]",
            f"{cand.tightening_torque_Nmm/1000:.1f}",
            f"{cand.cost_index:.1f}",
        )
    console.print(table)


def print_candidate_detail(cand: FastenerCandidate) -> None:
    """Print a detailed engineering breakdown of a single candidate."""
    console.rule(f"[bold blue]{cand.designation}[/bold blue]")

    # Identity
    console.print()
    table = Table(box=box.MINIMAL, show_header=False, padding=(0, 1))
    table.add_column("Property", style="bold", width=30)
    table.add_column("Value")

    rows = [
        ("Standard",            cand.standard),
        ("Grade / Property Class", cand.grade),
        ("Material",            cand.material_description),
        ("Coating",             cand.coating.value),
        ("Nominal diameter d",  f"{cand.nominal_diameter_mm:.1f} mm"),
        ("Length L",            f"{cand.length_mm:.1f} mm"),
        ("Thread (d x pitch)",  f"M{cand.nominal_diameter_mm:.0f} x {cand.thread.pitch_mm:.2f}"),
        ("Stress area As",      f"{cand.thread.stress_area_mm2:.4f} mm^2"),
        ("Minor diameter d1",   f"{cand.thread.minor_diameter_mm:.4f} mm"),
        ("Pitch diameter d2",   f"{cand.thread.pitch_diameter_mm:.4f} mm"),
        ("",                    ""),
        ("Proof load stress Sp",f"{cand.proof_load_stress_MPa:.1f} MPa"),
        ("Yield strength Rp0.2",f"{cand.yield_strength_MPa:.1f} MPa"),
        ("Tensile strength Rm", f"{cand.tensile_strength_MPa:.1f} MPa"),
        ("",                    ""),
        ("Tensile capacity",    f"{cand.tensile_capacity_N:,.0f} N"),
        ("Shear capacity",      f"{cand.shear_capacity_N:,.0f} N"),
        ("Assembly preload FV", f"{cand.preload_N:,.0f} N"),
        ("Tightening torque MA",f"{cand.tightening_torque_Nmm:,.0f} N.mm  ({cand.tightening_torque_Nmm/1000:.2f} N.m)"),
        ("",                    ""),
        ("Tensile utilisation", _uc_str(cand.tensile_utilization)),
        ("Shear utilisation",   _uc_str(cand.shear_utilization)),
        ("Combined utilisation",_uc_str(cand.combined_utilization)),
        ("Fatigue utilisation", _uc_str(cand.fatigue_utilization) if cand.fatigue_utilization > 0 else "N/A (static)"),
        ("Governing UC",        _uc_str(cand.utilization_ratio)),
        ("",                    ""),
        ("Corrosion suitability","Suitable" if cand.corrosion_suitable else "[red]NOT SUITABLE[/red]"),
        ("Cost index",          f"{cand.cost_index:.1f}"),
    ]
    for prop, val in rows:
        table.add_row(prop, val)
    console.print(table)

    if cand.warnings:
        console.print()
        console.print("[bold yellow]Warnings:[/bold yellow]")
        for w in cand.warnings:
            console.print(f"  [yellow]* {w}[/yellow]")

    if cand.disqualification_reasons:
        console.print()
        console.print("[bold red]Disqualification Reasons:[/bold red]")
        for r in cand.disqualification_reasons:
            console.print(f"  [red]* {r}[/red]")

    console.print()


def _uc_str(uc: float) -> str:
    """Format a utilisation ratio with colour coding."""
    if uc <= 0.75:
        return f"[green]{uc:.3f} (OK)[/green]"
    if uc <= 1.00:
        return f"[yellow]{uc:.3f} (OK, <75% margin)[/yellow]"
    return f"[red bold]{uc:.3f} (FAIL)[/red bold]"


def print_materials_table() -> None:
    """Print a table of supported materials."""
    from fastener_selector.materials.properties import MATERIAL_DATABASE
    table = Table(title="Supported Engineering Materials", box=box.SIMPLE_HEAD, header_style="bold blue")
    table.add_column("Key",              width=22)
    table.add_column("Name",             width=36)
    table.add_column("E [MPa]",          justify="right", width=10)
    table.add_column("Fy [MPa]",         justify="right", width=9)
    table.add_column("Fu [MPa]",         justify="right", width=9)
    table.add_column("Galv. idx",        justify="right", width=9)
    for key, mat in MATERIAL_DATABASE.items():
        table.add_row(
            key,
            mat.name,
            f"{mat.young_modulus_MPa:,.0f}",
            f"{mat.yield_strength_MPa:,.0f}",
            f"{mat.ultimate_strength_MPa:,.0f}",
            str(mat.galvanic_series_index),
        )
    console.print(table)


def print_standards_table() -> None:
    """Print a table of registered bolt grades."""
    from fastener_selector.standards.registry import StandardRegistry
    registry = StandardRegistry()
    grades = registry.all_bolt_grades()
    table = Table(title="Registered Bolt Grades", box=box.SIMPLE_HEAD, header_style="bold blue")
    table.add_column("Standard",  width=8)
    table.add_column("Grade ID",  width=12)
    table.add_column("Designation",width=30)
    table.add_column("Rm min [MPa]", justify="right", width=13)
    table.add_column("Rp0.2 [MPa]", justify="right", width=13)
    table.add_column("Sp [MPa]",    justify="right", width=10)
    table.add_column("HE risk",     justify="center", width=8)
    table.add_column("Cost idx",    justify="right",  width=9)
    for g in sorted(grades, key=lambda x: (x.standard_family, x.cost_index)):
        he = "[red]Yes[/red]" if g.hydrogen_embrittlement_risk else "[green]No[/green]"
        table.add_row(
            g.standard_family,
            g.raw_grade_id,
            g.designation,
            f"{g.tensile_strength_min_MPa:.0f}",
            f"{g.yield_strength_min_MPa:.0f}",
            f"{g.proof_load_MPa:.0f}",
            he,
            f"{g.cost_index:.1f}",
        )
    console.print(table)
