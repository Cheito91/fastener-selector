"""
Unified registry that aggregates all supported standard data into a single
queryable interface.

Usage
-----
    from fastener_selector.standards.registry import StandardRegistry
    registry = StandardRegistry()
    grade = registry.get_bolt_grade("ISO", "8.8")
    all_grades = registry.list_bolt_grades("ASTM")
"""

from __future__ import annotations

from dataclasses import dataclass

from fastener_selector.standards.astm import (
    ASTM_BOLT_GRADES,
    ASTM_NUT_GRADES,
    ASTMBoltGrade,
    ASTMNutGrade,
)
from fastener_selector.standards.iso import (
    ISO898_1_CLASSES,
    ISO898_2_NUT_CLASSES,
    ISO3506_1_CLASSES,
    ISO898_1_PropertyClass,
    ISO898_2_NutClass,
    ISO3506_1_PropertyClass,
)
from fastener_selector.standards.sae import (
    SAE_BOLT_GRADES,
    SAE_NUT_GRADES,
    SAEBoltGrade,
    SAENutGrade,
)

BoltGradeType = (
    ISO898_1_PropertyClass | ISO3506_1_PropertyClass | ASTMBoltGrade | SAEBoltGrade
)
NutGradeType = ISO898_2_NutClass | ASTMNutGrade | SAENutGrade


@dataclass
class NormalisedBoltGrade:
    """
    Vendor-neutral representation of a bolt grade for use by the selection engine.

    All values are in SI units (MPa, mm, etc.).
    """

    designation: str
    standard_family: str          # "ISO", "ASTM", "SAE"
    raw_grade_id: str             # Key in the source dictionary
    tensile_strength_min_MPa: float
    proof_load_MPa: float
    yield_strength_min_MPa: float
    hardness_max_HRC: float
    material_description: str
    hydrogen_embrittlement_risk: bool
    cost_index: float


@dataclass
class NormalisedNutGrade:
    """Vendor-neutral representation of a nut grade."""

    designation: str
    standard_family: str
    raw_grade_id: str
    proof_load_stress_MPa: float
    hardness_max_HRC: float
    material_description: str
    compatible_bolt_grade_ids: list[str]


class StandardRegistry:
    """
    Aggregated registry of all supported fastener standards.

    Provides normalised (unit-consistent) access to grade data regardless of the
    originating standard.
    """

    def __init__(self) -> None:
        self._bolt_grades: dict[str, NormalisedBoltGrade] = {}
        self._nut_grades: dict[str, NormalisedNutGrade] = {}
        self._build_registry()

    # ------------------------------------------------------------------
    # Public query interface
    # ------------------------------------------------------------------

    def get_bolt_grade(self, family: str, grade_id: str) -> NormalisedBoltGrade:
        """
        Return a normalised bolt grade.

        Parameters
        ----------
        family   : Standard family, case-insensitive: "ISO", "ASTM", "SAE".
        grade_id : Grade identifier as used in the source dictionary.

        Raises
        ------
        KeyError if the grade is not found.
        """
        key = self._make_key(family, grade_id)
        if key not in self._bolt_grades:
            raise KeyError(
                f"Bolt grade '{grade_id}' not found in standard family '{family}'. "
                f"Available grades: {self.list_bolt_grades(family)}"
            )
        return self._bolt_grades[key]

    def get_nut_grade(self, family: str, grade_id: str) -> NormalisedNutGrade:
        """Return a normalised nut grade."""
        key = self._make_key(family, grade_id)
        if key not in self._nut_grades:
            raise KeyError(
                f"Nut grade '{grade_id}' not found in standard family '{family}'. "
                f"Available grades: {self.list_nut_grades(family)}"
            )
        return self._nut_grades[key]

    def list_bolt_grades(self, family: str | None = None) -> list[str]:
        """
        Return a list of bolt grade identifiers, optionally filtered by family.
        """
        prefix = f"{family.upper()}::" if family else ""
        return [k.split("::")[1] for k in self._bolt_grades if k.startswith(prefix)]

    def list_nut_grades(self, family: str | None = None) -> list[str]:
        """Return a list of nut grade identifiers, optionally filtered by family."""
        prefix = f"{family.upper()}::" if family else ""
        return [k.split("::")[1] for k in self._nut_grades if k.startswith(prefix)]

    def all_bolt_grades(self) -> list[NormalisedBoltGrade]:
        """Return all registered normalised bolt grades."""
        return list(self._bolt_grades.values())

    def all_nut_grades(self) -> list[NormalisedNutGrade]:
        """Return all registered normalised nut grades."""
        return list(self._nut_grades.values())

    def compatible_nut_grades(self, bolt_grade: NormalisedBoltGrade) -> list[NormalisedNutGrade]:
        """Return nut grades that are compatible with the specified bolt grade."""
        results: list[NormalisedNutGrade] = []
        for nut in self._nut_grades.values():
            if bolt_grade.raw_grade_id in nut.compatible_bolt_grade_ids:
                results.append(nut)
        return results

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _make_key(family: str, grade_id: str) -> str:
        return f"{family.upper()}::{grade_id}"

    def _build_registry(self) -> None:
        self._register_iso_bolts()
        self._register_iso_stainless_bolts()
        self._register_iso_nuts()
        self._register_astm_bolts()
        self._register_astm_nuts()
        self._register_sae_bolts()
        self._register_sae_nuts()

    def _register_iso_bolts(self) -> None:
        for grade_id, grade in ISO898_1_CLASSES.items():
            key = self._make_key("ISO", grade_id)
            self._bolt_grades[key] = NormalisedBoltGrade(
                designation=f"ISO 898-1 Class {grade.property_class}",
                standard_family="ISO",
                raw_grade_id=grade_id,
                tensile_strength_min_MPa=float(grade.tensile_strength_min_MPa),
                proof_load_MPa=float(grade.proof_load_stress_MPa),
                yield_strength_min_MPa=float(grade.yield_stress_MPa),
                hardness_max_HRC=grade.hardness_max_HRC,
                material_description=grade.material_description,
                hydrogen_embrittlement_risk=(
                    grade.tensile_strength_min_MPa >= 1000
                ),
                cost_index=grade.cost_index,
            )

    def _register_iso_stainless_bolts(self) -> None:
        for grade_id, grade in ISO3506_1_CLASSES.items():
            key = self._make_key("ISO", grade_id)
            self._bolt_grades[key] = NormalisedBoltGrade(
                designation=f"ISO 3506-1 {grade.designation}",
                standard_family="ISO",
                raw_grade_id=grade_id,
                tensile_strength_min_MPa=float(grade.tensile_strength_min_MPa),
                proof_load_MPa=float(grade.proof_load_stress_MPa),
                yield_strength_min_MPa=float(grade.yield_stress_MPa),
                hardness_max_HRC=0.0,
                material_description=grade.material_description,
                hydrogen_embrittlement_risk=False,
                cost_index=grade.cost_index,
            )

    def _register_iso_nuts(self) -> None:
        for grade_id, grade in ISO898_2_NUT_CLASSES.items():
            key = self._make_key("ISO", grade_id)
            self._nut_grades[key] = NormalisedNutGrade(
                designation=f"ISO 898-2 Class {grade.property_class}",
                standard_family="ISO",
                raw_grade_id=grade_id,
                proof_load_stress_MPa=float(grade.proof_load_stress_MPa),
                hardness_max_HRC=0.0,
                material_description=grade.material_description,
                compatible_bolt_grade_ids=grade.compatible_bolt_classes,
            )

    def _register_astm_bolts(self) -> None:
        for grade_id, grade in ASTM_BOLT_GRADES.items():
            key = self._make_key("ASTM", grade_id)
            self._bolt_grades[key] = NormalisedBoltGrade(
                designation=grade.designation,
                standard_family="ASTM",
                raw_grade_id=grade_id,
                tensile_strength_min_MPa=grade.tensile_strength_min_MPa,
                proof_load_MPa=grade.proof_load_MPa,
                yield_strength_min_MPa=grade.yield_strength_min_MPa,
                hardness_max_HRC=grade.hardness_max_HRC,
                material_description=grade.material_description,
                hydrogen_embrittlement_risk=grade.hydrogen_embrittlement_risk,
                cost_index=grade.cost_index,
            )

    def _register_astm_nuts(self) -> None:
        for grade_id, grade in ASTM_NUT_GRADES.items():
            key = self._make_key("ASTM", grade_id)
            self._nut_grades[key] = NormalisedNutGrade(
                designation=grade.designation,
                standard_family="ASTM",
                raw_grade_id=grade_id,
                proof_load_stress_MPa=grade.proof_load_stress_MPa,
                hardness_max_HRC=grade.hardness_max_HRC,
                material_description=grade.material_description,
                compatible_bolt_grade_ids=grade.compatible_bolt_grades,
            )

    def _register_sae_bolts(self) -> None:
        for grade_id, grade in SAE_BOLT_GRADES.items():
            key = self._make_key("SAE", grade_id)
            self._bolt_grades[key] = NormalisedBoltGrade(
                designation=f"SAE J429 {grade.grade}",
                standard_family="SAE",
                raw_grade_id=grade_id,
                tensile_strength_min_MPa=grade.tensile_strength_min_MPa,
                proof_load_MPa=grade.proof_load_MPa,
                yield_strength_min_MPa=grade.yield_strength_min_MPa,
                hardness_max_HRC=grade.hardness_max_HRC,
                material_description=grade.material_description,
                hydrogen_embrittlement_risk=grade.hydrogen_embrittlement_risk,
                cost_index=grade.cost_index,
            )

    def _register_sae_nuts(self) -> None:
        for grade_id, grade in SAE_NUT_GRADES.items():
            key = self._make_key("SAE", grade_id)
            self._nut_grades[key] = NormalisedNutGrade(
                designation=f"SAE J995 {grade.grade}",
                standard_family="SAE",
                raw_grade_id=grade_id,
                proof_load_stress_MPa=grade.proof_load_stress_MPa,
                hardness_max_HRC=grade.hardness_max_HRC,
                material_description=grade.material_description,
                compatible_bolt_grade_ids=grade.compatible_bolt_grades,
            )
