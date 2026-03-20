"""
ASTM bolt and stud grade data.

References
----------
- ASTM A307-21   Standard Specification for Carbon Steel Bolts, Studs, and
                 Threaded Rod 60,000 PSI Tensile Strength
- ASTM A325-14   Standard Specification for Structural Bolts, Steel, Heat
                 Treated, 120/105 ksi Minimum Tensile Strength
- ASTM A354-20   Standard Specification for Quenched and Tempered Alloy
                 Steel Bolts, Studs, and Other Externally Threaded Fasteners
- ASTM A449-20   Standard Specification for Hex Cap Screws, Bolts and Studs,
                 Steel, Heat Treated, 120/105/90 ksi Minimum Tensile Strength
- ASTM A490-20   Standard Specification for Structural Bolts, Alloy Steel,
                 Heat Treated, 150 ksi Minimum Tensile Strength
- ASTM F3125-21  Standard Specification for High Strength Structural Bolts and
                 Assemblies (replaces A325 and A490 for new designs)
- ASTM A563-21   Standard Specification for Carbon and Alloy Steel Nuts
- ASTM A194-23   Standard Specification for Carbon and Alloy Steel Nuts for
                 Bolts for High-Pressure or High-Temperature Service
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class ASTMBoltGrade:
    """
    Mechanical properties for an ASTM bolt/stud grade.

    Strength values in ksi (kilopounds per square inch) and MPa.
    1 ksi = 6.89476 MPa.
    """

    designation: str          # e.g. "A325 Type 1"
    astm_standard: str
    tensile_strength_min_ksi: float
    proof_load_ksi: float
    yield_strength_min_ksi: float
    # Derived MPa values
    tensile_strength_min_MPa: float
    proof_load_MPa: float
    yield_strength_min_MPa: float
    elongation_min_pct: float
    reduction_area_min_pct: float
    hardness_min_HRC: float
    hardness_max_HRC: float
    material_description: str
    max_diameter_in: float        # maximum nominal diameter in inches
    hydrogen_embrittlement_risk: bool = field(default=False)
    cost_index: float = field(default=1.0)


@dataclass(frozen=True)
class ASTMNutGrade:
    """Mechanical properties for an ASTM nut grade."""

    designation: str
    astm_standard: str
    proof_load_stress_MPa: float
    hardness_min_HRC: float
    hardness_max_HRC: float
    material_description: str
    compatible_bolt_grades: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Conversion factor
# ---------------------------------------------------------------------------

_KSI_TO_MPA: float = 6.89476

# ---------------------------------------------------------------------------
# ASTM bolt grades
# ---------------------------------------------------------------------------

def _load_astm_bolt_grades() -> dict[str, ASTMBoltGrade]:
    from fastener_selector.db.repository import list_astm_bolt_grades
    result: dict[str, ASTMBoltGrade] = {}
    for row in list_astm_bolt_grades():
        result[row["grade_id"]] = ASTMBoltGrade(
            designation=row["designation"],
            astm_standard=row["astm_standard"],
            tensile_strength_min_ksi=float(row["tensile_strength_min_ksi"]),
            proof_load_ksi=float(row["proof_load_ksi"]),
            yield_strength_min_ksi=float(row["yield_strength_min_ksi"]),
            tensile_strength_min_MPa=float(row["tensile_strength_min_MPa"]),
            proof_load_MPa=float(row["proof_load_MPa"]),
            yield_strength_min_MPa=float(row["yield_strength_min_MPa"]),
            elongation_min_pct=float(row["elongation_min_pct"]),
            reduction_area_min_pct=float(row["reduction_area_min_pct"]),
            hardness_min_HRC=float(row["hardness_min_HRC"]),
            hardness_max_HRC=float(row["hardness_max_HRC"]),
            material_description=row["material_description"],
            max_diameter_in=float(row["max_diameter_in"]),
            hydrogen_embrittlement_risk=bool(row["hydrogen_embrittlement_risk"]),
            cost_index=float(row["cost_index"]),
        )
    return result


ASTM_BOLT_GRADES: dict[str, ASTMBoltGrade] = _load_astm_bolt_grades()


# ---------------------------------------------------------------------------
# ASTM nut grades (A563)
# ---------------------------------------------------------------------------

def _load_astm_nut_grades() -> dict[str, ASTMNutGrade]:
    from fastener_selector.db.repository import list_astm_nut_grades
    result: dict[str, ASTMNutGrade] = {}
    for row in list_astm_nut_grades():
        result[row["grade_id"]] = ASTMNutGrade(
            designation=row["designation"],
            astm_standard=row["astm_standard"],
            proof_load_stress_MPa=float(row["proof_load_stress_MPa"]),
            hardness_min_HRC=float(row["hardness_min_HRC"]),
            hardness_max_HRC=float(row["hardness_max_HRC"]),
            material_description=row["material_description"],
            compatible_bolt_grades=list(row["compatible_bolt_grades"] or []),
        )
    return result


ASTM_NUT_GRADES: dict[str, ASTMNutGrade] = _load_astm_nut_grades()
