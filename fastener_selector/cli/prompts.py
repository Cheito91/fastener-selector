"""
Interactive CLI prompts for the selection wizard.

All prompts use Typer's prompt() helper with sensible engineering
defaults.  Each ``ask_*`` function returns a validated fragment of the
full SelectionRequest.
"""

from __future__ import annotations

import typer

from fastener_selector.core.models import (
    ApplicationRequirements,
    CertificationLevel,
    CoatingType,
    CorrosionCategory,
    Environment,
    FastenerType,
    FluidContact,
    JointGeometry,
    JointType,
    LoadCase,
    LoadType,
    ThreadSeries,
)

# ---------------------------------------------------------------------------
# Individual section prompts
# ---------------------------------------------------------------------------

def ask_load_case() -> LoadCase:
    """Prompt the user for structural load data."""
    typer.echo("\n--- Load Case ---")
    axial = typer.prompt(
        "Applied axial (tensile) force per fastener [N]",
        default=0.0,
        type=float,
    )
    shear = typer.prompt(
        "Applied shear force per fastener [N]",
        default=0.0,
        type=float,
    )
    typer.echo(
        "Load type  [STATIC / DYNAMIC / IMPACT / CYCLIC_FULLY_REVERSED]",
    )
    load_type_choice = typer.prompt(
        "Load type",
        default="STATIC",
    ).upper()
    try:
        load_type = LoadType[load_type_choice]
    except KeyError:
        typer.echo(f"Unknown load type '{load_type_choice}', defaulting to STATIC.")
        load_type = LoadType.STATIC

    sf = typer.prompt(
        "Overall safety factor (>= 1.25)",
        default=2.0,
        type=float,
    )
    if sf < 1.25:
        typer.echo("Safety factor below minimum 1.25 – setting to 1.25.")
        sf = 1.25

    load_ratio = typer.prompt(
        "Fatigue load ratio R = Fmin/Fmax  (used only for fatigue loads)",
        default=0.1,
        type=float,
    )
    return LoadCase(
        axial_force_N=axial,
        shear_force_N=shear,
        load_type=load_type,
        safety_factor=sf,
        load_ratio_R=max(-1.0, min(1.0, load_ratio)),
    )


def ask_environment() -> Environment:
    """Prompt the user for environmental and service conditions."""
    typer.echo("\n--- Service Environment ---")
    typer.echo(
        "Corrosion categories per ISO 9223:\n"
        "  C1  Indoor, dry\n"
        "  C2  Indoor, humid / rural outdoor\n"
        "  C3  Moderate industrial / coastal\n"
        "  C4  Industrial / coastal, high humidity\n"
        "  C5  Marine, offshore, severe industrial\n"
        "  CX  Extremely aggressive (chemicals, offshore)\n"
        "  IM  Immersed (freshwater or seawater)\n"
    )
    cat_str = typer.prompt("Corrosion category", default="C2").upper()
    try:
        corr_cat = CorrosionCategory[cat_str]
    except KeyError:
        typer.echo(f"Unknown category '{cat_str}', defaulting to C2.")
        corr_cat = CorrosionCategory.C2

    t_min = typer.prompt("Minimum service temperature [degC]", default=0.0, type=float)
    t_max = typer.prompt("Maximum service temperature [degC]", default=80.0, type=float)
    if t_min >= t_max:
        typer.echo("Min temperature must be less than max temperature – using 0 / 80 degC.")
        t_min, t_max = 0.0, 80.0

    typer.echo(
        "\nFluid contact options:\n"
        "  NONE, WATER_FRESH, WATER_SEA, OIL, HYDRAULIC_FLUID, ACID_WEAK,\n"
        "  ACID_STRONG, ALKALI, FUEL, STEAM, AMMONIA, CHLORINE"
    )
    fluid_str = typer.prompt("Fluid contact", default="NONE").upper()
    try:
        fluid = FluidContact[fluid_str]
    except KeyError:
        typer.echo(f"Unknown fluid '{fluid_str}', defaulting to NONE.")
        fluid = FluidContact.NONE

    outdoor = typer.confirm("Outdoor or exposed location?", default=False)
    he_risk = typer.confirm("Hydrogen embrittlement risk environment?", default=False)
    galvanic_risk = typer.confirm("Galvanic coupling risk (dissimilar metals)?", default=False)

    return Environment(
        corrosion_category=corr_cat,
        temperature_min_C=t_min,
        temperature_max_C=t_max,
        fluid_contact=fluid,
        outdoor_exposure=outdoor,
        hydrogen_embrittlement_risk=he_risk,
        galvanic_coupling_risk=galvanic_risk,
    )


def ask_joint_geometry() -> JointGeometry:
    """Prompt the user for joint geometric parameters."""
    typer.echo("\n--- Joint Geometry ---")
    grip = typer.prompt(
        "Total grip length (thickness of clamped members) [mm]",
        default=25.0,
        type=float,
    )
    n_fasteners = typer.prompt(
        "Number of fasteners sharing the load",
        default=4,
        type=int,
    )
    typer.echo("Joint types: BEARING, FRICTION, MOMENT, FLANGE, SHEAR_TAB, ANCHOR")
    jtype_str = typer.prompt("Joint type", default="BEARING").upper()
    try:
        joint_type = JointType[jtype_str]
    except KeyError:
        typer.echo(f"Unknown joint type '{jtype_str}', defaulting to BEARING.")
        joint_type = JointType.BEARING

    clamped = typer.prompt(
        "Clamped member material (steel / aluminium / cast_iron / composite / other)",
        default="steel",
    ).lower()

    through_bolt = typer.confirm("Through-bolt (True) or tapped hole (False)?", default=True)
    engagement = 0.0
    if not through_bolt:
        engagement = typer.prompt(
            "Thread engagement length in tapped member [mm]",
            default=float(grip),
            type=float,
        )

    washers_u = typer.confirm("Washers under bolt head?", default=True)
    washers_n = typer.confirm("Washers under nut?", default=True)

    slip_coeff = 0.35
    if joint_type == JointType.SLIP_CRITICAL:
        slip_coeff = typer.prompt(
            "Slip coefficient (mu) for faying surface (typical: 0.35 for clean mill, 0.50 for blast-cleaned)",
            default=0.35,
            type=float,
        )

    return JointGeometry(
        grip_length_mm=grip,
        num_fasteners=n_fasteners,
        joint_type=joint_type,
        clamped_material=clamped,
        through_bolt=through_bolt,
        tapped_engagement_length_mm=engagement if not through_bolt else None,
        washer_under_head=washers_u,
        washer_under_nut=washers_n,
        slip_coefficient=max(0.1, min(0.6, slip_coeff)),
    )


def ask_application_requirements() -> ApplicationRequirements:
    """Prompt the user for application and hardware selection preferences."""
    typer.echo("\n--- Application Requirements ---")
    typer.echo("Fastener types: HEX_BOLT, STUD, SOCKET_HEAD_SCREW, FLANGE_BOLT, CARRIAGE_BOLT, HEX_NUT, FLANGE_NUT")
    ftype_str = typer.prompt("Fastener type", default="HEX_BOLT").upper()
    try:
        ftype = FastenerType[ftype_str]
    except KeyError:
        typer.echo(f"Unknown fastener type '{ftype_str}', defaulting to HEX_BOLT.")
        ftype = FastenerType.HEX_BOLT

    typer.echo("Thread series: ISO_METRIC_COARSE, ISO_METRIC_FINE, UNC, UNF")
    ts_str = typer.prompt("Thread series", default="ISO_METRIC_COARSE").upper()
    try:
        t_series = ThreadSeries[ts_str]
    except KeyError:
        typer.echo(f"Unknown thread series '{ts_str}', defaulting to ISO_METRIC_COARSE.")
        t_series = ThreadSeries.ISO_METRIC_COARSE

    d_min = typer.prompt("Minimum nominal diameter [mm]", default=6.0, type=float)
    d_max = typer.prompt("Maximum nominal diameter [mm]", default=36.0, type=float)

    typer.echo(
        "\nPreferred standard family:\n"
        "  ISO   – ISO 898-1 / ISO 3506-1\n"
        "  ASTM  – ASTM A307 / A325 / A490 / F3125\n"
        "  SAE   – SAE J429\n"
        "  ALL   – search all (default)"
    )
    pref_std = typer.prompt("Preferred standard", default="ALL").upper()
    if pref_std not in {"ISO", "ASTM", "SAE", "ALL"}:
        typer.echo("Unrecognised standard – searching ALL.")
        pref_std = "ALL"

    typer.echo(
        "\nCoating options (relevant for corrosion protection):\n"
        "  NONE, HOT_DIP_GALVANIZED, MECHANICAL_GALVANIZED, ELECTROPLATED_ZINC,\n"
        "  ZINC_PHOSPHATE, DACROMET, GEOMET, STAINLESS_PASSIVATED, NICKEL_PLATED,\n"
        "  CADMIUM_PLATED, PTFE_COATED, CERAMIC_COATED, BLACK_OXIDE"
    )
    coat_str = typer.prompt("Preferred coating", default="NONE").upper()
    try:
        coating = CoatingType[coat_str]
    except KeyError:
        typer.echo(f"Unknown coating '{coat_str}', defaulting to NONE.")
        coating = CoatingType.NONE

    typer.echo("Certification level: COMMERCIAL, STANDARD, STRUCTURAL, SAFETY_CRITICAL, PRESSURE_VESSEL")
    cert_str = typer.prompt("Certification level", default="STANDARD").upper()
    try:
        cert = CertificationLevel[cert_str]
    except KeyError:
        typer.echo(f"Unknown certification '{cert_str}', defaulting to STANDARD.")
        cert = CertificationLevel.STANDARD

    max_cost = typer.prompt(
        "Maximum cost index (1.0 = cheap, 10.0 = expensive — use 10.0 to include all)",
        default=10.0,
        type=float,
    )

    return ApplicationRequirements(
        fastener_type=ftype,
        thread_series=t_series,
        diameter_min_mm=d_min,
        diameter_max_mm=d_max,
        preferred_standard=pref_std,
        coating=coating,
        certification_level=cert,
        max_cost_index=max_cost,
    )
