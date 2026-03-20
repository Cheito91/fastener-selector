"""
SAE bolt and nut grade data per SAE J429 (bolts) and SAE J995 (nuts).

References
----------
- SAE J429:2020  Mechanical and Material Requirements for Externally Threaded
                 Fasteners
- SAE J995:2020  Mechanical and Material Requirements for Steel Nuts
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class SAEBoltGrade:
    """Mechanical properties for an SAE bolt/screw grade per SAE J429."""

    grade: str
    tensile_strength_min_MPa: float
    proof_load_MPa: float
    yield_strength_min_MPa: float
    elongation_min_pct: float
    reduction_area_min_pct: float
    hardness_min_HRB: float     # Rockwell B scale
    hardness_max_HRC: float     # Rockwell C scale
    material_description: str
    min_diameter_in: float
    max_diameter_in: float
    hydrogen_embrittlement_risk: bool = field(default=False)
    cost_index: float = field(default=1.0)


@dataclass(frozen=True)
class SAENutGrade:
    """Mechanical properties for an SAE nut grade per SAE J995."""

    grade: str
    proof_load_stress_MPa: float
    hardness_min_HRB: float
    hardness_max_HRC: float
    material_description: str
    compatible_bolt_grades: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# SAE J429 bolt grades
# ---------------------------------------------------------------------------

def _load_sae_bolt_grades() -> dict[str, SAEBoltGrade]:
    from fastener_selector.db.repository import list_sae_bolt_grades
    result: dict[str, SAEBoltGrade] = {}
    for row in list_sae_bolt_grades():
        result[row["grade_id"]] = SAEBoltGrade(
            grade=row["grade"],
            tensile_strength_min_MPa=float(row["tensile_strength_min_MPa"]),
            proof_load_MPa=float(row["proof_load_MPa"]),
            yield_strength_min_MPa=float(row["yield_strength_min_MPa"]),
            elongation_min_pct=float(row["elongation_min_pct"]),
            reduction_area_min_pct=float(row["reduction_area_min_pct"]),
            hardness_min_HRB=float(row["hardness_min_HRB"]),
            hardness_max_HRC=float(row["hardness_max_HRC"]),
            material_description=row["material_description"],
            min_diameter_in=float(row["min_diameter_in"]),
            max_diameter_in=float(row["max_diameter_in"]),
            hydrogen_embrittlement_risk=bool(row["hydrogen_embrittlement_risk"]),
            cost_index=float(row["cost_index"]),
        )
    return result


SAE_BOLT_GRADES: dict[str, SAEBoltGrade] = _load_sae_bolt_grades()


# ---------------------------------------------------------------------------
# SAE J995 nut grades
# ---------------------------------------------------------------------------

def _load_sae_nut_grades() -> dict[str, SAENutGrade]:
    from fastener_selector.db.repository import list_sae_nut_grades
    result: dict[str, SAENutGrade] = {}
    for row in list_sae_nut_grades():
        result[row["grade_id"]] = SAENutGrade(
            grade=row["grade"],
            proof_load_stress_MPa=float(row["proof_load_stress_MPa"]),
            hardness_min_HRB=float(row["hardness_min_HRB"]),
            hardness_max_HRC=float(row["hardness_max_HRC"]),
            material_description=row["material_description"],
            compatible_bolt_grades=list(row["compatible_bolt_grades"] or []),
        )
    return result


SAE_NUT_GRADES: dict[str, SAENutGrade] = _load_sae_nut_grades()
