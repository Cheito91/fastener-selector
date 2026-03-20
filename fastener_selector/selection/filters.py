"""
Candidate pre-filtering logic.

Applies hard constraints to eliminate candidates that violate any mandatory
requirement before the full capacity analysis is performed.
"""

from __future__ import annotations

from fastener_selector.core.models import (
    ApplicationRequirements,
    CoatingType,
    Environment,
    LoadCase,
    LoadType,
)
from fastener_selector.materials.corrosion import (
    CorrosionRating,
    evaluate_corrosion_suitability,
)
from fastener_selector.materials.temperature import check_low_temperature_suitability

# ---------------------------------------------------------------------------
# Candidate description (flat record for filtering)
# ---------------------------------------------------------------------------

class CandidateSpec:
    """
    Minimal specification of a candidate fastener entry in the candidate pool.
    """

    __slots__ = (
        "standard_family",
        "grade_id",
        "nominal_diameter_mm",
        "material_key",
        "tensile_strength_MPa",
        "proof_load_MPa",
        "yield_strength_MPa",
        "cost_index",
        "hydrogen_embrittlement_risk",
        "hardness_max_HRC",
        "material_description",
        "designation",
    )

    def __init__(
        self,
        standard_family: str,
        grade_id: str,
        nominal_diameter_mm: float,
        material_key: str,
        tensile_strength_MPa: float,
        proof_load_MPa: float,
        yield_strength_MPa: float,
        cost_index: float,
        hydrogen_embrittlement_risk: bool,
        hardness_max_HRC: float,
        material_description: str,
        designation: str,
    ) -> None:
        self.standard_family = standard_family
        self.grade_id = grade_id
        self.nominal_diameter_mm = nominal_diameter_mm
        self.material_key = material_key
        self.tensile_strength_MPa = tensile_strength_MPa
        self.proof_load_MPa = proof_load_MPa
        self.yield_strength_MPa = yield_strength_MPa
        self.cost_index = cost_index
        self.hydrogen_embrittlement_risk = hydrogen_embrittlement_risk
        self.hardness_max_HRC = hardness_max_HRC
        self.material_description = material_description
        self.designation = designation


# ---------------------------------------------------------------------------
# Filter functions
# ---------------------------------------------------------------------------

def filter_by_standard(
    candidates: list[CandidateSpec],
    preferred_standard: str | None,
) -> list[CandidateSpec]:
    """Keep only candidates from the preferred standard family."""
    if preferred_standard is None:
        return candidates
    upper = preferred_standard.upper()
    return [c for c in candidates if c.standard_family.upper() == upper]


def filter_by_diameter(
    candidates: list[CandidateSpec],
    diameter_min_mm: float | None,
    diameter_max_mm: float | None,
) -> list[CandidateSpec]:
    """Keep candidates whose nominal diameter falls within [d_min, d_max]."""
    result = []
    for c in candidates:
        if diameter_min_mm is not None and c.nominal_diameter_mm < diameter_min_mm:
            continue
        if diameter_max_mm is not None and c.nominal_diameter_mm > diameter_max_mm:
            continue
        result.append(c)
    return result


def filter_by_cost(
    candidates: list[CandidateSpec],
    max_cost_index: float | None,
) -> list[CandidateSpec]:
    """Keep candidates whose cost index does not exceed the specified maximum."""
    if max_cost_index is None:
        return candidates
    return [c for c in candidates if c.cost_index <= max_cost_index]


def filter_by_corrosion(
    candidates: list[CandidateSpec],
    environment: Environment,
    coating: CoatingType,
) -> tuple[list[CandidateSpec], dict[str, str]]:
    """
    Remove candidates that are not suitable for the specified corrosion environment.

    Returns the filtered list and a dict of {designation: rejection_reason} for
    candidates that were removed.
    """
    accepted: list[CandidateSpec] = []
    rejected: dict[str, str] = {}

    for c in candidates:
        evaluation = evaluate_corrosion_suitability(
            material_key=c.material_key,
            coating=coating,
            corrosion_category=environment.corrosion_category,
            fluid_contact=environment.fluid_contact,
            hydrogen_embrittlement_risk=(
                environment.hydrogen_embrittlement_risk or c.hydrogen_embrittlement_risk
            ),
            tensile_strength_MPa=c.tensile_strength_MPa,
            outdoor_exposure=environment.outdoor_exposure,
        )
        if evaluation.rating == CorrosionRating.NOT_SUITABLE:
            rejected[c.designation] = (
                f"Corrosion rating NOT_SUITABLE for category "
                f"{environment.corrosion_category.value}: "
                + " | ".join(evaluation.warnings or ["Incompatible material/environment."])
            )
        else:
            accepted.append(c)

    return accepted, rejected


def filter_by_temperature(
    candidates: list[CandidateSpec],
    temperature_min_C: float,
) -> tuple[list[CandidateSpec], dict[str, str]]:
    """
    Remove candidates that are unsuitable for the minimum service temperature.
    """
    accepted: list[CandidateSpec] = []
    rejected: dict[str, str] = {}

    for c in candidates:
        suitable, message = check_low_temperature_suitability(
            c.material_key, temperature_min_C
        )
        if not suitable:
            rejected[c.designation] = message
        else:
            accepted.append(c)

    return accepted, rejected


def filter_by_hydrogen_embrittlement(
    candidates: list[CandidateSpec],
    environment: Environment,
) -> tuple[list[CandidateSpec], dict[str, str]]:
    """
    Reject high-strength fasteners in hydrogen embrittlement environments.

    Per ASTM F1940 and ISO 898-1:
      - Risk is significant for Rm > 1000 MPa in HE environments.
      - Critical for Rm > 1200 MPa.
    """
    if not environment.hydrogen_embrittlement_risk:
        return candidates, {}

    accepted: list[CandidateSpec] = []
    rejected: dict[str, str] = {}

    for c in candidates:
        if c.tensile_strength_MPa > 1200.0:
            rejected[c.designation] = (
                f"Rm = {c.tensile_strength_MPa:.0f} MPa exceeds 1200 MPa threshold "
                "in a hydrogen embrittlement environment (ASTM F1940). "
                "Use lower property class (max 10.9 / Grade 8 / F3125-A325)."
            )
        else:
            accepted.append(c)

    return accepted, rejected


def filter_by_load_type(
    candidates: list[CandidateSpec],
    load: LoadCase,
) -> tuple[list[CandidateSpec], dict[str, str]]:
    """
    Apply load-type-specific constraints.

    - Impact loads: exclude brittle or high-hardness materials.
    - Dynamic loads: warn against 12.9 / A490 without specific fatigue data.
    """
    accepted: list[CandidateSpec] = []
    rejected: dict[str, str] = {}

    for c in candidates:
        if load.load_type == LoadType.IMPACT:
            if c.hardness_max_HRC > 39.0:
                rejected[c.designation] = (
                    f"Grade '{c.grade_id}' has hardness > 39 HRC and is NOT recommended "
                    "for impact loading (risk of brittle fracture)."
                )
                continue
        accepted.append(c)

    return accepted, rejected


def apply_all_filters(
    candidates: list[CandidateSpec],
    requirements: ApplicationRequirements,
    environment: Environment,
    load: LoadCase,
) -> tuple[list[CandidateSpec], dict[str, list[str]]]:
    """
    Apply all hard constraint filters in sequence.

    Returns
    -------
    (accepted_candidates, rejection_log)
    where rejection_log maps designation -> list of reasons.
    """
    rejection_log: dict[str, list[str]] = {}

    def _log_rejections(reasons: dict[str, str]) -> None:
        for desig, reason in reasons.items():
            rejection_log.setdefault(desig, []).append(reason)

    # Standard family
    if requirements.preferred_standard:
        before = len(candidates)
        candidates = filter_by_standard(candidates, requirements.preferred_standard)
        # Log nothing here; standard filter is a preference, not a disqualification

    # Diameter range
    candidates = filter_by_diameter(
        candidates,
        requirements.diameter_min_mm,
        requirements.diameter_max_mm,
    )

    # Cost constraint
    candidates = filter_by_cost(candidates, requirements.max_cost_index)

    # Corrosion suitability
    coating = requirements.coating or CoatingType.NONE
    candidates, rejected_corr = filter_by_corrosion(candidates, environment, coating)
    _log_rejections(rejected_corr)

    # Temperature suitability
    candidates, rejected_temp = filter_by_temperature(
        candidates, environment.temperature_min_C
    )
    _log_rejections(rejected_temp)

    # Hydrogen embrittlement
    candidates, rejected_he = filter_by_hydrogen_embrittlement(candidates, environment)
    _log_rejections(rejected_he)

    # Load type constraints
    candidates, rejected_load = filter_by_load_type(candidates, load)
    _log_rejections(rejected_load)

    return candidates, rejection_log
