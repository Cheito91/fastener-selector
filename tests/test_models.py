"""
Unit tests for fastener_selector.core.models.

Verifies Pydantic validation rules, field constraints and enum membership.
"""

from __future__ import annotations

import pytest
from pydantic import ValidationError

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


# ---------------------------------------------------------------------------
# LoadCase
# ---------------------------------------------------------------------------

class TestLoadCase:
    def test_valid_static(self) -> None:
        lc = LoadCase(
            axial_force_N=10_000.0,
            shear_force_N=5_000.0,
            load_type=LoadType.STATIC,
            safety_factor=2.0,
        )
        assert lc.axial_force_N == 10_000.0
        assert lc.shear_force_N == 5_000.0
        assert lc.safety_factor == 2.0

    def test_safety_factor_minimum_enforced(self) -> None:
        with pytest.raises(ValidationError):
            LoadCase(
                axial_force_N=1000.0,
                shear_force_N=0.0,
                load_type=LoadType.STATIC,
                safety_factor=1.0,  # below minimum 1.25
            )

    def test_safety_factor_at_minimum_accepted(self) -> None:
        lc = LoadCase(
            axial_force_N=1000.0,
            shear_force_N=0.0,
            load_type=LoadType.STATIC,
            safety_factor=1.25,
        )
        assert lc.safety_factor == pytest.approx(1.25)

    def test_negative_forces_rejected(self) -> None:
        with pytest.raises(ValidationError):
            LoadCase(
                axial_force_N=-100.0,
                shear_force_N=0.0,
                load_type=LoadType.STATIC,
                safety_factor=2.0,
            )

    def test_load_ratio_bounds(self) -> None:
        # load_ratio_R must be in [-1.0, 1.0]
        with pytest.raises(ValidationError):
            LoadCase(
                axial_force_N=1000.0,
                shear_force_N=0.0,
                load_type=LoadType.CYCLIC_FULLY_REVERSED,
                safety_factor=2.0,
                load_ratio_R=1.5,
            )


# ---------------------------------------------------------------------------
# Environment
# ---------------------------------------------------------------------------

class TestEnvironment:
    def test_valid(self) -> None:
        env = Environment(
            corrosion_category=CorrosionCategory.C3,
            temperature_min_C=-10.0,
            temperature_max_C=120.0,
        )
        assert env.corrosion_category == CorrosionCategory.C3

    def test_temperature_min_must_be_less_than_max(self) -> None:
        with pytest.raises(ValidationError):
            Environment(
                corrosion_category=CorrosionCategory.C1,
                temperature_min_C=50.0,
                temperature_max_C=50.0,  # equal: should fail
            )

    def test_temperature_inversion_rejected(self) -> None:
        with pytest.raises(ValidationError):
            Environment(
                corrosion_category=CorrosionCategory.C1,
                temperature_min_C=100.0,
                temperature_max_C=20.0,
            )

    def test_defaults(self) -> None:
        env = Environment(
            corrosion_category=CorrosionCategory.C1,
            temperature_min_C=0.0,
            temperature_max_C=40.0,
        )
        assert env.fluid_contact == FluidContact.NONE
        assert env.outdoor_exposure is False
        assert env.hydrogen_embrittlement_risk is False


# ---------------------------------------------------------------------------
# JointGeometry
# ---------------------------------------------------------------------------

class TestJointGeometry:
    def test_valid_through_bolt(self) -> None:
        jg = JointGeometry(
            grip_length_mm=30.0,
            num_fasteners=4,
            joint_type=JointType.BEARING,
            clamped_material="steel",
        )
        assert jg.through_bolt is True
        assert jg.num_fasteners == 4

    def test_zero_grip_length_rejected(self) -> None:
        with pytest.raises(ValidationError):
            JointGeometry(
                grip_length_mm=0.0,
                num_fasteners=2,
                joint_type=JointType.BEARING,
                clamped_material="steel",
            )

    def test_zero_fasteners_rejected(self) -> None:
        with pytest.raises(ValidationError):
            JointGeometry(
                grip_length_mm=20.0,
                num_fasteners=0,
                joint_type=JointType.BEARING,
                clamped_material="steel",
            )

    def test_slip_coefficient_bounds(self) -> None:
        with pytest.raises(ValidationError):
            JointGeometry(
                grip_length_mm=20.0,
                num_fasteners=2,
                joint_type=JointType.FRICTION,
                clamped_material="steel",
                slip_coefficient=0.0,  # below 0.1 minimum
            )


# ---------------------------------------------------------------------------
# ApplicationRequirements
# ---------------------------------------------------------------------------

class TestApplicationRequirements:
    def test_valid(self) -> None:
        ar = ApplicationRequirements(
            fastener_type=FastenerType.HEX_BOLT,
            thread_series=ThreadSeries.ISO_METRIC_COARSE,
            diameter_min_mm=6.0,
            diameter_max_mm=24.0,
            preferred_standard="ISO",
        )
        assert ar.preferred_standard == "ISO"

    def test_diameter_range_inversion_rejected(self) -> None:
        with pytest.raises(ValidationError):
            ApplicationRequirements(
                fastener_type=FastenerType.HEX_BOLT,
                thread_series=ThreadSeries.ISO_METRIC_COARSE,
                diameter_min_mm=30.0,
                diameter_max_mm=10.0,  # max < min
                preferred_standard="ISO",
            )

    def test_positive_diameter_enforced(self) -> None:
        with pytest.raises(ValidationError):
            ApplicationRequirements(
                fastener_type=FastenerType.HEX_BOLT,
                thread_series=ThreadSeries.ISO_METRIC_COARSE,
                diameter_min_mm=-5.0,
                diameter_max_mm=24.0,
                preferred_standard="ISO",
            )


# ---------------------------------------------------------------------------
# SelectionRequest (integration of sub-models)
# ---------------------------------------------------------------------------

class TestSelectionRequest:
    def _make_request(self) -> SelectionRequest:
        return SelectionRequest(
            load=LoadCase(
                axial_force_N=50_000.0,
                shear_force_N=10_000.0,
                load_type=LoadType.STATIC,
                safety_factor=2.0,
            ),
            environment=Environment(
                corrosion_category=CorrosionCategory.C2,
                temperature_min_C=0.0,
                temperature_max_C=80.0,
            ),
            joint=JointGeometry(
                grip_length_mm=40.0,
                num_fasteners=4,
                joint_type=JointType.BEARING,
                clamped_material="steel",
            ),
            requirements=ApplicationRequirements(
                fastener_type=FastenerType.HEX_BOLT,
                thread_series=ThreadSeries.ISO_METRIC_COARSE,
                diameter_min_mm=8.0,
                diameter_max_mm=24.0,
                preferred_standard="ISO",
            ),
        )

    def test_round_trip_json(self) -> None:
        req = self._make_request()
        json_str = req.model_dump_json()
        req2 = SelectionRequest.model_validate_json(json_str)
        assert req2.load.axial_force_N == req.load.axial_force_N
        assert req2.environment.corrosion_category == req.environment.corrosion_category
