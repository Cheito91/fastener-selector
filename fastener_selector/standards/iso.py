"""
ISO property class data for bolts, screws and nuts.

References
----------
- ISO 898-1:2013  Mechanical properties of fasteners made of carbon steel and
                  alloy steel -- Part 1: Bolts, screws and studs with specified
                  property classes
- ISO 898-2:2012  Mechanical properties of fasteners made of carbon steel and
                  alloy steel -- Part 2: Nuts with specified proof load values
- ISO 3506-1:2020 Fasteners made of austenitic, martensitic and ferritic
                  stainless steel -- Part 1: Bolts, screws and studs
- ISO 3506-2:2020 Fasteners made of austenitic, martensitic and ferritic
                  stainless steel -- Part 2: Nuts
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class ISO898_1_PropertyClass:
    """
    Mechanical properties for a bolt/screw property class per ISO 898-1:2013.

    All stress values in MPa; hardness in Vickers (HV) and Rockwell (HRC).
    """

    property_class: str
    tensile_strength_min_MPa: int       # Rm_min
    tensile_strength_max_MPa: int       # Rm_max  (0 = no upper limit specified)
    proof_load_stress_MPa: int          # Sp  (for d <= 16 mm unless noted)
    yield_stress_MPa: int               # Rp0.2 or ReL
    elongation_min_pct: float           # A5 minimum elongation [%]
    hardness_min_HV: int
    hardness_max_HV: int
    hardness_max_HRC: float             # 0 = not specified
    material_description: str
    max_diameter_mm: int                # Maximum nominal diameter for this class
    cost_index: float = field(default=1.0)


@dataclass(frozen=True)
class ISO898_2_NutClass:
    """
    Mechanical properties for a nut property class per ISO 898-2:2012.

    Proof load stress values in MPa.
    """

    property_class: str
    proof_load_stress_MPa: int          # Sp
    hardness_min_HV: int
    hardness_max_HV: int
    material_description: str
    max_diameter_mm: int
    compatible_bolt_classes: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class ISO3506_1_PropertyClass:
    """
    Mechanical properties for stainless steel bolts per ISO 3506-1:2020.

    Steel group: A (austenitic), C (martensitic), F (ferritic).
    """

    designation: str              # e.g. "A2-70"
    steel_group: str              # "A", "C", or "F"
    grade: str                    # e.g. "A2", "A4", "C1"
    strength_class: str           # e.g. "70", "80"
    tensile_strength_min_MPa: int
    proof_load_stress_MPa: int
    yield_stress_MPa: int
    elongation_min_pct: float
    hardness_max_HV: int
    material_description: str
    cost_index: float = field(default=3.5)


# ---------------------------------------------------------------------------
# ISO 898-1 property classes -- bolts and screws
# ---------------------------------------------------------------------------

def _load_iso_bolt_classes() -> dict[str, ISO898_1_PropertyClass]:
    from fastener_selector.db.repository import list_iso_bolt_classes
    result: dict[str, ISO898_1_PropertyClass] = {}
    for row in list_iso_bolt_classes():
        result[row["property_class"]] = ISO898_1_PropertyClass(
            property_class=row["property_class"],
            tensile_strength_min_MPa=int(row["tensile_strength_min_MPa"]),
            tensile_strength_max_MPa=int(row["tensile_strength_max_MPa"]),
            proof_load_stress_MPa=int(row["proof_load_stress_MPa"]),
            yield_stress_MPa=int(row["yield_stress_MPa"]),
            elongation_min_pct=float(row["elongation_min_pct"]),
            hardness_min_HV=int(row["hardness_min_HV"]),
            hardness_max_HV=int(row["hardness_max_HV"]),
            hardness_max_HRC=float(row["hardness_max_HRC"]),
            material_description=row["material_description"],
            max_diameter_mm=int(row["max_diameter_mm"]),
            cost_index=float(row["cost_index"]),
        )
    return result


ISO898_1_CLASSES: dict[str, ISO898_1_PropertyClass] = _load_iso_bolt_classes()


# ---------------------------------------------------------------------------
# ISO 898-2 property classes -- nuts
# ---------------------------------------------------------------------------

def _load_iso_nut_classes() -> dict[str, ISO898_2_NutClass]:
    from fastener_selector.db.repository import list_iso_nut_classes
    result: dict[str, ISO898_2_NutClass] = {}
    for row in list_iso_nut_classes():
        result[row["property_class"]] = ISO898_2_NutClass(
            property_class=row["property_class"],
            proof_load_stress_MPa=int(row["proof_load_stress_MPa"]),
            hardness_min_HV=int(row["hardness_min_HV"]),
            hardness_max_HV=int(row["hardness_max_HV"]),
            material_description=row["material_description"],
            max_diameter_mm=int(row["max_diameter_mm"]),
            compatible_bolt_classes=list(row["compatible_bolt_classes"] or []),
        )
    return result


ISO898_2_NUT_CLASSES: dict[str, ISO898_2_NutClass] = _load_iso_nut_classes()


# ---------------------------------------------------------------------------
# ISO 3506-1 -- stainless steel bolts and screws
# ---------------------------------------------------------------------------

def _load_iso_stainless_classes() -> dict[str, ISO3506_1_PropertyClass]:
    from fastener_selector.db.repository import list_iso_stainless_classes
    result: dict[str, ISO3506_1_PropertyClass] = {}
    for row in list_iso_stainless_classes():
        result[row["designation"]] = ISO3506_1_PropertyClass(
            designation=row["designation"],
            steel_group=row["steel_group"],
            grade=row["grade"],
            strength_class=row["strength_class"],
            tensile_strength_min_MPa=int(row["tensile_strength_min_MPa"]),
            proof_load_stress_MPa=int(row["proof_load_stress_MPa"]),
            yield_stress_MPa=int(row["yield_stress_MPa"]),
            elongation_min_pct=float(row["elongation_min_pct"]),
            hardness_max_HV=int(row["hardness_max_HV"]),
            material_description=row["material_description"],
            cost_index=float(row["cost_index"]),
        )
    return result




ISO3506_1_CLASSES: dict[str, ISO3506_1_PropertyClass] = _load_iso_stainless_classes()
