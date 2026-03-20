"""
Engineering report generator.

Produces a detailed plain-text engineering report from a SelectionResult.
The report structure follows standard engineering calculation sheet conventions.
"""

from __future__ import annotations

import textwrap
from datetime import datetime

from fastener_selector.core.models import SelectionResult

_LINE_WIDTH = 100
_SEPARATOR = "-" * _LINE_WIDTH
_DOUBLE_SEP = "=" * _LINE_WIDTH


def generate_text_report(result: SelectionResult, top_n: int = 5) -> str:
    """
    Generate a formatted engineering calculation sheet as a plain-text string.

    Parameters
    ----------
    result : SelectionResult from SelectionEngine.select().
    top_n  : Number of top-ranked candidates to detail in the report.

    Returns
    -------
    Multi-line string suitable for printing or saving to a text file.
    """
    lines: list[str] = []
    req = result.request

    # Header
    lines.append(_DOUBLE_SEP)
    lines.append("FASTENER SELECTION ENGINEERING REPORT")
    lines.append(f"Generated : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append("Standard  : Fastener Selector v1.0.0")
    lines.append(_DOUBLE_SEP)

    # 1. Input summary
    lines.append("")
    lines.append("1. DESIGN INPUT SUMMARY")
    lines.append(_SEPARATOR)

    # Load case
    load = req.load
    lines.append("  Load Case")
    lines.append(f"    Axial force (per joint)  : {load.axial_force_N:>12,.1f}  N")
    lines.append(f"    Shear force (per joint)  : {load.shear_force_N:>12,.1f}  N")
    lines.append(f"    Bending moment           : {load.bending_moment_Nmm:>12,.1f}  N.mm")
    lines.append(f"    Load type                : {load.load_type.value}")
    lines.append(f"    Safety factor            : {load.safety_factor:>12.2f}")
    lines.append(f"    Cyclic stress ratio R    : {load.load_ratio_R:>12.3f}")

    # Environment
    env = req.environment
    lines.append("")
    lines.append("  Environment")
    lines.append(f"    Corrosion category (ISO 9223) : {env.corrosion_category.value}")
    lines.append(f"    Temperature range            : {env.temperature_min_C:.1f} to {env.temperature_max_C:.1f}  degC")
    lines.append(f"    Fluid contact                : {env.fluid_contact.value}")
    lines.append(f"    Outdoor exposure             : {'Yes' if env.outdoor_exposure else 'No'}")
    lines.append(f"    H2 embrittlement risk        : {'Yes' if env.hydrogen_embrittlement_risk else 'No'}")
    lines.append(f"    Galvanic coupling risk       : {'Yes' if env.galvanic_coupling_risk else 'No'}")

    # Joint geometry
    joint = req.joint
    lines.append("")
    lines.append("  Joint Geometry")
    lines.append(f"    Grip length              : {joint.grip_length_mm:>12.1f}  mm")
    lines.append(f"    Number of fasteners      : {joint.num_fasteners:>12d}")
    lines.append(f"    Joint type               : {joint.joint_type.value}")
    lines.append(f"    Clamped material         : {joint.clamped_material}")
    lines.append(f"    Through-bolt config.     : {'Yes' if joint.through_bolt else 'No (tapped hole)'}")
    if not joint.through_bolt and joint.tapped_engagement_length_mm:
        lines.append(f"    Thread engagement        : {joint.tapped_engagement_length_mm:>12.1f}  mm")
    lines.append(f"    Slip coefficient         : {joint.slip_coefficient:>12.3f}")

    # Requirements
    reqs = req.requirements
    lines.append("")
    lines.append("  Application Requirements")
    lines.append(f"    Thread series            : {reqs.thread_series.value}")
    lines.append(f"    Preferred standard       : {reqs.preferred_standard or 'Any'}")
    lines.append(f"    Coating                  : {reqs.coating.value if reqs.coating else 'None'}")
    lines.append(f"    Diameter range           : {reqs.diameter_min_mm or '-'} to {reqs.diameter_max_mm or '-'}  mm")
    lines.append(f"    Certification level      : {reqs.certification_level.value}")

    # 2. Process summary
    lines.append("")
    lines.append("2. SELECTION PROCESS SUMMARY")
    lines.append(_SEPARATOR)
    lines.append(f"  Total candidates evaluated : {result.total_candidates_evaluated}")
    lines.append(f"  Qualified candidates       : {result.total_qualified}")
    lines.append(f"  Governing failure mode     : {result.governing_failure_mode}")
    for note in result.notes:
        lines.append(f"  Note: {note}")

    # 3. Force demand per bolt
    n = joint.num_fasteners
    lines.append("")
    lines.append("3. FORCE DEMAND PER FASTENER")
    lines.append(_SEPARATOR)
    lines.append(f"  Tensile demand per bolt    : {load.axial_force_N/n:>12,.1f}  N")
    lines.append(f"  Shear demand per bolt      : {load.shear_force_N/n:>12,.1f}  N")

    # 4. Top candidates
    qualified_only = [c for c in result.candidates if c.is_qualified]
    lines.append("")
    lines.append(f"4. TOP {min(top_n, len(qualified_only))} QUALIFIED CANDIDATES (ranked by utilisation, then cost)")
    lines.append(_SEPARATOR)

    if not qualified_only:
        lines.append("  No qualified candidates found. Review inputs, increase number of fasteners,")
        lines.append("  or relax constraint parameters.")
    else:
        for rank, cand in enumerate(qualified_only[:top_n], start=1):
            lines.append("")
            lines.append(f"  Rank {rank}:  {cand.designation}")
            lines.append(f"  {'Standard':<25}: {cand.standard}")
            lines.append(f"  {'Grade':<25}: {cand.grade}")
            lines.append(f"  {'Material':<25}: {_wrap(cand.material_description, 70, indent=27)}")
            lines.append(f"  {'Coating':<25}: {cand.coating.value}")
            lines.append(f"  {'Nominal diameter':<25}: {cand.nominal_diameter_mm:.1f}  mm")
            lines.append(f"  {'Length':<25}: {cand.length_mm:.1f}  mm")
            lines.append(f"  {'Thread (d x pitch)':<25}: M{cand.nominal_diameter_mm:.0f} x {cand.thread.pitch_mm:.2f}")
            lines.append(f"  {'Stress area As':<25}: {cand.thread.stress_area_mm2:.2f}  mm^2")
            lines.append("")
            lines.append(f"  {'Proof load stress Sp':<25}: {cand.proof_load_stress_MPa:.1f}  MPa")
            lines.append(f"  {'Yield strength Rp0.2':<25}: {cand.yield_strength_MPa:.1f}  MPa")
            lines.append(f"  {'Tensile strength Rm':<25}: {cand.tensile_strength_MPa:.1f}  MPa")
            lines.append("")
            lines.append(f"  {'Tensile capacity':<25}: {cand.tensile_capacity_N:>10,.0f}  N")
            lines.append(f"  {'Shear capacity':<25}: {cand.shear_capacity_N:>10,.0f}  N")
            lines.append(f"  {'Preload (min, F_V_min)':<25}: {cand.preload_N:>10,.0f}  N")
            lines.append(f"  {'Tightening torque M_A':<25}: {cand.tightening_torque_Nmm:>10,.0f}  N.mm  ({cand.tightening_torque_Nmm/1000:.1f} N.m)")
            lines.append("")

            def _uc_pass(uc: float) -> str:
                return "OK" if uc <= 1.0 else "FAIL"

            lines.append(f"  {'Tensile utilisation UC_t':<25}: {cand.tensile_utilization:.3f}   [{_uc_pass(cand.tensile_utilization)}]")
            lines.append(f"  {'Shear utilisation UC_v':<25}: {cand.shear_utilization:.3f}   [{_uc_pass(cand.shear_utilization)}]")
            lines.append(f"  {'Combined utilisation UC':<25}: {cand.combined_utilization:.3f}   [{_uc_pass(cand.combined_utilization)}]")
            if cand.fatigue_utilization > 0:
                lines.append(f"  {'Fatigue utilisation UC_f':<25}: {cand.fatigue_utilization:.3f}   [{_uc_pass(cand.fatigue_utilization)}]")
            lines.append(f"  {'Governing UC (max)':<25}: {cand.utilization_ratio:.3f}   [{_uc_pass(cand.utilization_ratio)}]")
            lines.append(f"  {'Corrosion suitability':<25}: {'Suitable' if cand.corrosion_suitable else 'NOT SUITABLE'}")
            if cand.corrosion_notes:
                lines.append(f"  {'Corrosion notes':<25}: {_wrap(cand.corrosion_notes, 70, indent=27)}")
            lines.append(f"  {'Cost index':<25}: {cand.cost_index:.1f}")
            if cand.warnings:
                lines.append("")
                lines.append("  Warnings:")
                for w in cand.warnings:
                    lines.append(f"    - {_wrap(w, 92, indent=6)}")
            lines.append(_SEPARATOR)

    # 5. Disqualified candidates summary
    disqualified = [c for c in result.candidates if not c.is_qualified]
    if disqualified:
        lines.append("")
        lines.append(f"5. DISQUALIFIED CANDIDATES ({len(disqualified)} entries, first 10 shown)")
        lines.append(_SEPARATOR)
        for cand in disqualified[:10]:
            lines.append(f"  {cand.designation}")
            for reason in cand.disqualification_reasons[:2]:
                lines.append(f"    Reason: {_wrap(reason, 90, indent=12)}")
        if len(disqualified) > 10:
            lines.append(f"  ... and {len(disqualified)-10} more.")

    # Footer
    lines.append("")
    lines.append(_DOUBLE_SEP)
    lines.append("END OF REPORT")
    lines.append(_DOUBLE_SEP)

    return "\n".join(lines)


def _wrap(text: str, width: int, indent: int = 0) -> str:
    """Wrap a string to the specified width with optional indent."""
    wrapped = textwrap.fill(text, width=width, subsequent_indent=" " * indent)
    return wrapped
