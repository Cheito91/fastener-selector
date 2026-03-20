"""
Corrosion compatibility module.

Evaluates whether a fastener material / coating combination is adequate for a
given environment, based on:

  - ISO 9223:2012  Classification of corrosivity of atmospheres
  - ISO 9224:2012  Guiding values for the corrosivity categories (mass loss data)
  - ISO 12944-2:2017 Paints and varnishes -- corrosivity categories
  - ASTM B117  Salt spray (fog) testing standard
  - ASTM A153  Zinc coating on steel hardware (hot-dip)
  - ASTM F2329  Hot-dip zinc coating for high-strength fasteners

References for galvanic series (emf series in seawater):
  - Fontana, M.G., "Corrosion Engineering", 3rd ed., McGraw-Hill, 1986.
  - ASM Metals Handbook Vol. 13, "Corrosion".
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from fastener_selector.core.models import (
    CoatingType,
    CorrosionCategory,
    FluidContact,
)

# ---------------------------------------------------------------------------
# Corrosion suitability rating
# ---------------------------------------------------------------------------

class CorrosionRating(str, Enum):
    """
    Corrosion suitability rating for a material + coating + environment combination.
    """

    EXCELLENT = "EXCELLENT"      # Long-term resistance; minimal maintenance
    GOOD = "GOOD"                # Adequate resistance; periodic inspection recommended
    MARGINAL = "MARGINAL"        # Borderline; protective measures required
    NOT_SUITABLE = "NOT_SUITABLE"# Significant corrosion risk; do not use


@dataclass(frozen=True)
class CorrosionEvaluation:
    """Result of evaluating corrosion suitability."""

    rating: CorrosionRating
    notes: list[str]
    warnings: list[str]


# ---------------------------------------------------------------------------
# Minimum acceptable coating per corrosion category (ISO 9223)
# ---------------------------------------------------------------------------
# Maps (material_key, corrosion_category) -> CorrosionRating
# material_key as used in materials.properties.MATERIAL_DATABASE

_BASE_MATERIAL_RATINGS: dict[tuple[str, CorrosionCategory], CorrosionRating] = {
    # Carbon steels -- bare (no protective coating)
    ("carbon_steel_low",   CorrosionCategory.C1): CorrosionRating.GOOD,
    ("carbon_steel_low",   CorrosionCategory.C2): CorrosionRating.MARGINAL,
    ("carbon_steel_low",   CorrosionCategory.C3): CorrosionRating.NOT_SUITABLE,
    ("carbon_steel_low",   CorrosionCategory.C4): CorrosionRating.NOT_SUITABLE,
    ("carbon_steel_low",   CorrosionCategory.C5): CorrosionRating.NOT_SUITABLE,
    ("carbon_steel_low",   CorrosionCategory.CX): CorrosionRating.NOT_SUITABLE,
    ("carbon_steel_medium",CorrosionCategory.C1): CorrosionRating.GOOD,
    ("carbon_steel_medium",CorrosionCategory.C2): CorrosionRating.MARGINAL,
    ("carbon_steel_medium",CorrosionCategory.C3): CorrosionRating.NOT_SUITABLE,
    ("carbon_steel_medium",CorrosionCategory.C4): CorrosionRating.NOT_SUITABLE,
    ("carbon_steel_medium",CorrosionCategory.C5): CorrosionRating.NOT_SUITABLE,
    ("carbon_steel_medium",CorrosionCategory.CX): CorrosionRating.NOT_SUITABLE,
    ("alloy_steel_4140",   CorrosionCategory.C1): CorrosionRating.GOOD,
    ("alloy_steel_4140",   CorrosionCategory.C2): CorrosionRating.MARGINAL,
    ("alloy_steel_4140",   CorrosionCategory.C3): CorrosionRating.NOT_SUITABLE,
    ("alloy_steel_4140",   CorrosionCategory.C4): CorrosionRating.NOT_SUITABLE,
    ("alloy_steel_4140",   CorrosionCategory.C5): CorrosionRating.NOT_SUITABLE,
    ("alloy_steel_4140",   CorrosionCategory.CX): CorrosionRating.NOT_SUITABLE,
    ("alloy_steel_4340",   CorrosionCategory.C1): CorrosionRating.GOOD,
    ("alloy_steel_4340",   CorrosionCategory.C2): CorrosionRating.MARGINAL,
    ("alloy_steel_4340",   CorrosionCategory.C3): CorrosionRating.NOT_SUITABLE,
    ("alloy_steel_4340",   CorrosionCategory.C4): CorrosionRating.NOT_SUITABLE,
    ("alloy_steel_4340",   CorrosionCategory.C5): CorrosionRating.NOT_SUITABLE,
    ("alloy_steel_4340",   CorrosionCategory.CX): CorrosionRating.NOT_SUITABLE,
    # Stainless steels
    ("ss_304",             CorrosionCategory.C1): CorrosionRating.EXCELLENT,
    ("ss_304",             CorrosionCategory.C2): CorrosionRating.EXCELLENT,
    ("ss_304",             CorrosionCategory.C3): CorrosionRating.GOOD,
    ("ss_304",             CorrosionCategory.C4): CorrosionRating.MARGINAL,
    ("ss_304",             CorrosionCategory.C5): CorrosionRating.NOT_SUITABLE,
    ("ss_304",             CorrosionCategory.CX): CorrosionRating.NOT_SUITABLE,
    ("ss_316",             CorrosionCategory.C1): CorrosionRating.EXCELLENT,
    ("ss_316",             CorrosionCategory.C2): CorrosionRating.EXCELLENT,
    ("ss_316",             CorrosionCategory.C3): CorrosionRating.EXCELLENT,
    ("ss_316",             CorrosionCategory.C4): CorrosionRating.GOOD,
    ("ss_316",             CorrosionCategory.C5): CorrosionRating.MARGINAL,
    ("ss_316",             CorrosionCategory.CX): CorrosionRating.NOT_SUITABLE,
    ("ss_316L",            CorrosionCategory.C1): CorrosionRating.EXCELLENT,
    ("ss_316L",            CorrosionCategory.C2): CorrosionRating.EXCELLENT,
    ("ss_316L",            CorrosionCategory.C3): CorrosionRating.EXCELLENT,
    ("ss_316L",            CorrosionCategory.C4): CorrosionRating.GOOD,
    ("ss_316L",            CorrosionCategory.C5): CorrosionRating.MARGINAL,
    ("ss_316L",            CorrosionCategory.CX): CorrosionRating.NOT_SUITABLE,
    ("ss_410",             CorrosionCategory.C1): CorrosionRating.GOOD,
    ("ss_410",             CorrosionCategory.C2): CorrosionRating.GOOD,
    ("ss_410",             CorrosionCategory.C3): CorrosionRating.MARGINAL,
    ("ss_410",             CorrosionCategory.C4): CorrosionRating.NOT_SUITABLE,
    ("ss_410",             CorrosionCategory.C5): CorrosionRating.NOT_SUITABLE,
    ("ss_410",             CorrosionCategory.CX): CorrosionRating.NOT_SUITABLE,
    # Titanium
    ("titanium_grade5",    CorrosionCategory.C1): CorrosionRating.EXCELLENT,
    ("titanium_grade5",    CorrosionCategory.C2): CorrosionRating.EXCELLENT,
    ("titanium_grade5",    CorrosionCategory.C3): CorrosionRating.EXCELLENT,
    ("titanium_grade5",    CorrosionCategory.C4): CorrosionRating.EXCELLENT,
    ("titanium_grade5",    CorrosionCategory.C5): CorrosionRating.EXCELLENT,
    ("titanium_grade5",    CorrosionCategory.CX): CorrosionRating.EXCELLENT,
    # Inconel 718
    ("inconel_718",        CorrosionCategory.C1): CorrosionRating.EXCELLENT,
    ("inconel_718",        CorrosionCategory.C2): CorrosionRating.EXCELLENT,
    ("inconel_718",        CorrosionCategory.C3): CorrosionRating.EXCELLENT,
    ("inconel_718",        CorrosionCategory.C4): CorrosionRating.EXCELLENT,
    ("inconel_718",        CorrosionCategory.C5): CorrosionRating.EXCELLENT,
    ("inconel_718",        CorrosionCategory.CX): CorrosionRating.EXCELLENT,
}

# Coating improvement increments (shifts the category upward)
# Maps coating -> number of corrosion categories improved
_COATING_IMPROVEMENT: dict[CoatingType, int] = {
    CoatingType.NONE: 0,
    CoatingType.BLACK_OXIDE: 0,           # Negligible corrosion protection
    CoatingType.ZINC_PHOSPHATE: 1,        # Provides primer adhesion, minimal standalone
    CoatingType.ELECTROPLATED_ZINC: 1,    # ~96h neutral salt spray per ASTM B117
    CoatingType.MECHANICAL_GALVANIZED: 2, # ~400h salt spray
    CoatingType.HOT_DIP_GALVANIZED: 3,   # ~1000h salt spray; not for Grade > 10.9
    CoatingType.DACROMET: 3,
    CoatingType.GEOMET: 3,
    CoatingType.NICKEL_PLATED: 2,
    CoatingType.PTFE_COATED: 2,
    CoatingType.CERAMIC_COATED: 3,
    CoatingType.STAINLESS_PASSIVATED: 0, # No additional benefit; already stainless
    CoatingType.CADMIUM_PLATED: 3,       # Excellent but restricted (RoHS / REACH)
}

# Fluids that are incompatible with specific materials
_FLUID_INCOMPATIBILITY: dict[tuple[str, FluidContact], str] = {
    ("ss_304",          FluidContact.WATER_SEA):   "304 SS susceptible to pitting in chloride-bearing seawater",
    ("ss_304",          FluidContact.CHLORINE):    "304 SS inadequate for chlorine environments",
    ("ss_410",          FluidContact.WATER_SEA):   "410 martensitic SS corrodes rapidly in seawater",
    ("ss_410",          FluidContact.ACID_WEAK):   "410 SS susceptible to acid environments",
    ("carbon_steel_low",FluidContact.ACID_WEAK):   "Carbon steel corrodes rapidly in acid",
    ("carbon_steel_low",FluidContact.ACID_STRONG): "Carbon steel inadequate for strong acid",
    ("carbon_steel_low",FluidContact.WATER_SEA):   "Unprotected carbon steel corrodes rapidly in seawater",
    ("carbon_steel_medium",FluidContact.ACID_WEAK):"Carbon steel corrodes rapidly in acid",
    ("carbon_steel_medium",FluidContact.WATER_SEA):"Unprotected carbon steel corrodes rapidly in seawater",
    ("aluminium_6061_T6",FluidContact.ALKALI):     "Aluminium dissolves in strong alkali",
    ("aluminium_6061_T6",FluidContact.ACID_STRONG):"Aluminium corrodes in strong acid",
    ("aluminium_2024_T4",FluidContact.ALKALI):     "Aluminium dissolves in strong alkali",
    ("aluminium_2024_T4",FluidContact.WATER_SEA):  "2024 aluminium is susceptible to pitting corrosion in seawater",
}

# ---------------------------------------------------------------------------
# Galvanic compatibility
# ---------------------------------------------------------------------------
# Based on galvanic series index in MaterialProperties:
# difference <= 2: acceptable
# 3-5: monitor / insulate if possible
# > 5: galvanic corrosion risk; must insulate

_GALVANIC_ACCEPTABLE_DELTA: int = 2
_GALVANIC_WARNING_DELTA: int = 5


def evaluate_galvanic_compatibility(
    fastener_galvanic_index: int,
    substrate_galvanic_index: int,
) -> tuple[str, str]:
    """
    Evaluate galvanic compatibility between fastener and substrate.

    Parameters
    ----------
    fastener_galvanic_index  : Galvanic series index of the fastener material.
    substrate_galvanic_index : Galvanic series index of the substrate material.

    Returns
    -------
    (status, message) where status is "OK", "WARNING", or "CRITICAL".
    """
    delta = abs(fastener_galvanic_index - substrate_galvanic_index)
    if delta <= _GALVANIC_ACCEPTABLE_DELTA:
        return "OK", "Materials are galvanically compatible."
    if delta <= _GALVANIC_WARNING_DELTA:
        return "WARNING", (
            f"Galvanic series difference of {delta}. "
            "Consider insulating washer/bushing or compatible material pair."
        )
    return "CRITICAL", (
        f"Galvanic series difference of {delta}. "
        "High galvanic corrosion risk. "
        "Use isolation sleeve, gasket, or change fastener / substrate material."
    )


# ---------------------------------------------------------------------------
# Main evaluation function
# ---------------------------------------------------------------------------

def evaluate_corrosion_suitability(
    material_key: str,
    coating: CoatingType,
    corrosion_category: CorrosionCategory,
    fluid_contact: FluidContact,
    hydrogen_embrittlement_risk: bool,
    tensile_strength_MPa: float,
    outdoor_exposure: bool,
) -> CorrosionEvaluation:
    """
    Evaluate whether a material / coating combination is adequate for the
    specified environment.

    Parameters
    ----------
    material_key               : Key in MATERIAL_DATABASE.
    coating                    : Applied surface treatment.
    corrosion_category         : ISO 9223 corrosivity category.
    fluid_contact              : Type of fluid in direct contact.
    hydrogen_embrittlement_risk: True if HE-prone environment (acid, galvanic, etc.)
    tensile_strength_MPa       : Bolt tensile strength (for HE threshold check).
    outdoor_exposure           : True if exposed to weather.

    Returns
    -------
    CorrosionEvaluation dataclass with rating, notes, and warnings.
    """
    notes: list[str] = []
    warnings: list[str] = []

    # --- Base material rating at given category ---
    base_key = (material_key, corrosion_category)
    base_rating = _BASE_MATERIAL_RATINGS.get(base_key, CorrosionRating.NOT_SUITABLE)

    # --- Coating improvement ---
    improvement = _COATING_IMPROVEMENT.get(coating, 0)
    categories_ordered = [
        CorrosionCategory.C1,
        CorrosionCategory.C2,
        CorrosionCategory.C3,
        CorrosionCategory.C4,
        CorrosionCategory.C5,
        CorrosionCategory.CX,
    ]
    ratings_ordered = [
        CorrosionRating.NOT_SUITABLE,
        CorrosionRating.MARGINAL,
        CorrosionRating.GOOD,
        CorrosionRating.EXCELLENT,
    ]

    # Effective category index after coating improvement
    cat_idx = categories_ordered.index(corrosion_category)
    effective_cat_idx = max(0, cat_idx - improvement)
    effective_cat = categories_ordered[effective_cat_idx]
    effective_key = (material_key, effective_cat)
    effective_rating = _BASE_MATERIAL_RATINGS.get(effective_key, CorrosionRating.NOT_SUITABLE)

    if coating != CoatingType.NONE and improvement > 0:
        notes.append(
            f"Coating '{coating.value}' improves effective corrosion performance "
            f"from category {corrosion_category.value} to {effective_cat.value}."
        )

    # --- Hot-dip galvanizing restriction for high-strength bolts ---
    if coating == CoatingType.HOT_DIP_GALVANIZED and tensile_strength_MPa > 1000.0:
        warnings.append(
            "Hot-dip galvanizing is NOT recommended for fasteners with "
            "tensile strength > 1000 MPa due to hydrogen embrittlement risk "
            "(ASTM F2329, ISO 10684 clause 4.4). "
            "Consider mechanical galvanizing or Dacromet instead."
        )
        if tensile_strength_MPa > 1200.0:
            effective_rating = CorrosionRating.NOT_SUITABLE

    # --- Electroplated zinc restriction ---
    if coating == CoatingType.ELECTROPLATED_ZINC and tensile_strength_MPa >= 1040.0:
        warnings.append(
            "Electroplated zinc requires controlled baking (190 degC, >= 4h) "
            "to relieve hydrogen embrittlement after plating (ASTM B633, ISO 4042). "
            "Not recommended for 12.9 or A490 bolts."
        )

    # --- Cadmium restriction (RoHS / REACH) ---
    if coating == CoatingType.CADMIUM_PLATED:
        warnings.append(
            "Cadmium plating is restricted under EU RoHS Directive and REACH "
            "regulation. Verify regulatory compliance before specifying."
        )

    # --- Fluid incompatibility ---
    fluid_key = (material_key, fluid_contact)
    if fluid_key in _FLUID_INCOMPATIBILITY:
        warnings.append(_FLUID_INCOMPATIBILITY[fluid_key])
        if effective_rating in (CorrosionRating.GOOD, CorrosionRating.EXCELLENT):
            effective_rating = CorrosionRating.MARGINAL

    # --- Hydrogen embrittlement ---
    if hydrogen_embrittlement_risk and tensile_strength_MPa > 1000.0:
        warnings.append(
            "Environment presents hydrogen embrittlement risk. "
            "Tensile strength exceeds 1000 MPa threshold per ASTM F1940. "
            "Specify slow strain rate testing (ASTM F519) or use lower-strength grade."
        )

    if hydrogen_embrittlement_risk and tensile_strength_MPa > 1200.0:
        warnings.append(
            "CRITICAL: Fastener tensile strength > 1200 MPa in hydrogen-charging "
            "environment. Hydrogen stress cracking is highly probable. "
            "Downgrade to maximum 10.9 / Grade 8 class."
        )

    # --- Outdoor exposure notes ---
    if outdoor_exposure and effective_rating == CorrosionRating.MARGINAL:
        notes.append(
            "Outdoor exposure combined with marginal corrosion rating: "
            "specify inspection intervals and contingency replacement budget."
        )

    return CorrosionEvaluation(
        rating=effective_rating,
        notes=notes,
        warnings=warnings,
    )
