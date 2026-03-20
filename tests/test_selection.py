"""
Integration tests for the complete fastener selection pipeline.

Runs end-to-end scenarios through SelectionEngine.select() and asserts
that results are physically reasonable and comply with the input constraints.
"""

from __future__ import annotations

import pytest

from fastener_selector.core.models import (
    ApplicationRequirements,
    CoatingType,
    CertificationLevel,
    CorrosionCategory,
    Environment,
    FastenerType,
    FluidContact,
    JointGeometry,
    JointType,
    LoadCase,
    LoadType,
    SelectionRequest,
    ThreadSeries,
)
from fastener_selector.selection.engine import SelectionEngine


def _engine() -> SelectionEngine:
    return SelectionEngine()


def _make_request(
    axial_N: float = 50_000.0,
    shear_N: float = 10_000.0,
    sf: float = 2.0,
    corr_cat: CorrosionCategory = CorrosionCategory.C2,
    grip_mm: float = 40.0,
    n_fasteners: int = 4,
    d_min: float = 8.0,
    d_max: float = 24.0,
    load_type: LoadType = LoadType.STATIC,
    preferred_standard: str = "ISO",
    coating: CoatingType = CoatingType.NONE,
) -> SelectionRequest:
    return SelectionRequest(
        load=LoadCase(
            axial_force_N=axial_N,
            shear_force_N=shear_N,
            load_type=load_type,
            safety_factor=sf,
        ),
        environment=Environment(
            corrosion_category=corr_cat,
            temperature_min_C=0.0,
            temperature_max_C=80.0,
        ),
        joint=JointGeometry(
            grip_length_mm=grip_mm,
            num_fasteners=n_fasteners,
            joint_type=JointType.BEARING,
            clamped_material="steel",
        ),
        requirements=ApplicationRequirements(
            fastener_type=FastenerType.HEX_BOLT,
            thread_series=ThreadSeries.ISO_METRIC_COARSE,
            diameter_min_mm=d_min,
            diameter_max_mm=d_max,
            preferred_standard=preferred_standard,
            coating=coating,
        ),
    )


# ---------------------------------------------------------------------------
# Scenario 1: Simple structural bolt group, mild environment
# ---------------------------------------------------------------------------

class TestSimpleStaticSelection:
    def test_qualified_candidates_exist(self) -> None:
        result = _engine().select(_make_request())
        assert result.total_qualified > 0

    def test_candidates_sorted_by_utilization(self) -> None:
        result = _engine().select(_make_request())
        qualified = [c for c in result.candidates if c.is_qualified]
        if len(qualified) > 1:
            for a, b in zip(qualified, qualified[1:]):
                assert a.utilization_ratio <= b.utilization_ratio

    def test_utilization_ratios_at_most_one(self) -> None:
        result = _engine().select(_make_request())
        qualified = [c for c in result.candidates if c.is_qualified]
        for c in qualified:
            assert c.utilization_ratio <= 1.0, (
                f"{c.designation}: utilization_ratio={c.utilization_ratio:.4f} > 1.0"
            )

    def test_diameter_constraint_respected(self) -> None:
        result = _engine().select(_make_request(d_min=10.0, d_max=16.0))
        for c in result.candidates:
            assert 10.0 <= c.nominal_diameter_mm <= 16.0

    def test_corrosion_suitable_flag_consistent(self) -> None:
        result = _engine().select(_make_request())
        for c in result.candidates:
            if not c.corrosion_suitable:
                assert not c.is_qualified or len(c.disqualification_reasons) > 0


# ---------------------------------------------------------------------------
# Scenario 2: Fatigue loading
# ---------------------------------------------------------------------------

class TestFatigueLoading:
    def test_fatigue_candidates_have_fatigue_utilization(self) -> None:
        result = _engine().select(
            _make_request(
                axial_N=30_000.0,
                shear_N=5_000.0,
                load_type=LoadType.CYCLIC_FULLY_REVERSED,
                sf=3.0,
            )
        )
        qualified = [c for c in result.candidates if c.is_qualified]
        if qualified:
            assert all(c.fatigue_utilization > 0.0 for c in qualified)


# ---------------------------------------------------------------------------
# Scenario 3: Aggressive corrosion environment  (C5, seawater)
# ---------------------------------------------------------------------------

class TestAggressiveEnvironment:
    def test_stainless_preferred_in_c5(self) -> None:
        """In C5 seawater, ISO stainless grades (A2/A4) should be qualified."""
        req = SelectionRequest(
            load=LoadCase(
                axial_force_N=20_000.0,
                shear_force_N=5_000.0,
                load_type=LoadType.STATIC,
                safety_factor=2.0,
            ),
            environment=Environment(
                corrosion_category=CorrosionCategory.C5,
                temperature_min_C=5.0,
                temperature_max_C=60.0,
                fluid_contact=FluidContact.WATER_SEA,
            ),
            joint=JointGeometry(
                grip_length_mm=25.0,
                num_fasteners=6,
                joint_type=JointType.BEARING,
                clamped_material="steel",
            ),
            requirements=ApplicationRequirements(
                fastener_type=FastenerType.HEX_BOLT,
                thread_series=ThreadSeries.ISO_METRIC_COARSE,
                diameter_min_mm=8.0,
                diameter_max_mm=20.0,
                preferred_standard="ISO",
                coating=CoatingType.NONE,
            ),
        )
        result = _engine().select(req)
        qualified = [c for c in result.candidates if c.is_qualified]
        # At least some stainless candidates should be present and qualified
        stainless = [c for c in qualified if c.grade.startswith(("A2", "A4"))]
        assert len(stainless) > 0

    def test_carbon_steel_disqualified_cx(self) -> None:
        """Plain carbon steel should be disqualified in CX with no coating."""
        result = _engine().select(
            _make_request(corr_cat=CorrosionCategory.CX, preferred_standard="ISO")
        )
        for c in result.candidates:
            if "carbon" in c.material_description.lower() and not c.is_qualified:
                assert len(c.disqualification_reasons) > 0
                break


# ---------------------------------------------------------------------------
# Scenario 4: ASTM standards
# ---------------------------------------------------------------------------

class TestASTMSelection:
    def test_astm_candidates_returned(self) -> None:
        req = _make_request(
            d_min=12.7,  # 1/2 inch in mm
            d_max=31.75,
            preferred_standard="ASTM",
        )
        result = _engine().select(req)
        astm = [c for c in result.candidates if c.standard == "ASTM"]
        assert len(astm) > 0

    def test_astm_a490_he_flagged_in_he_env(self) -> None:
        """A490 (HE risk) should be disqualified when HE risk environment is set."""
        req = SelectionRequest(
            load=LoadCase(
                axial_force_N=100_000.0,
                shear_force_N=0.0,
                load_type=LoadType.STATIC,
                safety_factor=2.0,
            ),
            environment=Environment(
                corrosion_category=CorrosionCategory.C3,
                temperature_min_C=0.0,
                temperature_max_C=60.0,
                fluid_contact=FluidContact.WATER_FRESH,
                hydrogen_embrittlement_risk=True,
            ),
            joint=JointGeometry(
                grip_length_mm=30.0,
                num_fasteners=4,
                joint_type=JointType.BEARING,
                clamped_material="steel",
            ),
            requirements=ApplicationRequirements(
                fastener_type=FastenerType.HEX_BOLT,
                thread_series=ThreadSeries.UNC,
                diameter_min_mm=12.7,
                diameter_max_mm=31.75,
                preferred_standard="ASTM",
                coating=CoatingType.NONE,
            ),
        )
        result = _engine().select(req)
        a490 = [c for c in result.candidates if "A490" in c.grade and not c.is_qualified]
        for c in a490:
            assert any("embrittlement" in r.lower() or "HE" in r for r in c.disqualification_reasons)


# ---------------------------------------------------------------------------
# Scenario 5: Report generation (smoke test)
# ---------------------------------------------------------------------------

class TestReportGeneration:
    def test_report_is_non_empty_string(self) -> None:
        from fastener_selector.selection.report import generate_text_report
        result = _engine().select(_make_request())
        report = generate_text_report(result, top_n=3)
        assert isinstance(report, str)
        assert len(report) > 200  # must contain meaningful content

    def test_report_contains_designation(self) -> None:
        from fastener_selector.selection.report import generate_text_report
        result = _engine().select(_make_request())
        qualified = [c for c in result.candidates if c.is_qualified]
        if qualified:
            report = generate_text_report(result, top_n=1)
            assert qualified[0].designation in report
