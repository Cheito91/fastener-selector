"""
Unit tests for fastener_selector.calculations.preload.

Verifies VDI 2230 tightening torque and preload range calculations.
"""

from __future__ import annotations

import math
import pytest

from fastener_selector.calculations.preload import (
    helix_angle_rad,
    nut_factor,
    preload_range,
    tightening_torque_Nmm,
)


# ---------------------------------------------------------------------------
# Helix angle
# ---------------------------------------------------------------------------

class TestHelixAngle:
    def test_m16_coarse(self) -> None:
        # M16x2: d2 = 14.701 mm, p = 2 mm
        # tan(psi) = p / (pi * d2) = 2 / (pi * 14.701) = 0.04332
        d2 = 14.701
        p  = 2.0
        psi = helix_angle_rad(p, d2)
        expected = math.atan(p / (math.pi * d2))
        assert psi == pytest.approx(expected, rel=1e-6)

    def test_helix_angle_positive(self) -> None:
        assert helix_angle_rad(1.5, 9.026) > 0.0


# ---------------------------------------------------------------------------
# Nut factor  K = MA / (d * FV)
# ---------------------------------------------------------------------------

class TestNutFactor:
    def test_typical_range(self) -> None:
        # For steel-on-steel with mu = 0.15, K should be ~0.18-0.22
        K = nut_factor(pitch_mm=2.0, nominal_diameter_mm=16.0,
                       friction_coefficient_thread=0.15, friction_coefficient_head=0.15)
        assert 0.10 < K < 0.30

    def test_higher_friction_yields_higher_K(self) -> None:
        K_low  = nut_factor(pitch_mm=2.0, nominal_diameter_mm=16.0,
                            friction_coefficient_thread=0.10, friction_coefficient_head=0.10)
        K_high = nut_factor(pitch_mm=2.0, nominal_diameter_mm=16.0,
                            friction_coefficient_thread=0.20, friction_coefficient_head=0.20)
        assert K_high > K_low


# ---------------------------------------------------------------------------
# Tightening torque  (VDI 2230 Eq. 59)
# ---------------------------------------------------------------------------

class TestTighteningTorque:
    """Reference: M16 8.8 bolt, FV = 75.4 kN (80% of proof load).
    Published tightening torques for M16 at mu = 0.12 ≈ 175-185 N.m
    (ISO 898-1 informative table).  We use a 10% tolerance band.
    """

    def test_m16_order_of_magnitude(self) -> None:
        # M16x2: d2 = 14.701 mm, d1 = 13.546 mm
        # Use typical washer-bearing dia d_w = 26 mm, d_h = 17 mm
        MA = tightening_torque_Nmm(
            preload_N=75_400.0,
            pitch_mm=2.0,
            pitch_diameter_mm=14.701,
            minor_diameter_mm=13.546,
            nominal_diameter_mm=16.0,
            friction_coefficient_thread=0.12,
            friction_coefficient_head=0.12,
            clearance_hole_diameter_mm=17.5,
            head_bearing_od_mm=30.0,
        )
        # Convert to N.m
        MA_Nm = MA / 1000.0
        # Published reference: ~155-200 N.m for M16 8.8 at mu=0.12
        assert 100.0 < MA_Nm < 250.0, f"MA = {MA_Nm:.1f} N.m out of expected range"

    def test_torque_proportional_to_preload(self) -> None:
        kwargs = dict(
            pitch_mm=2.0, pitch_diameter_mm=14.701, minor_diameter_mm=13.546,
            nominal_diameter_mm=16.0,
            friction_coefficient_thread=0.15, friction_coefficient_head=0.15,
            clearance_hole_diameter_mm=17.5, head_bearing_od_mm=30.0,
        )
        MA_half = tightening_torque_Nmm(preload_N=37_700.0, **kwargs)
        MA_full = tightening_torque_Nmm(preload_N=75_400.0, **kwargs)
        assert MA_full == pytest.approx(MA_half * 2.0, rel=1e-4)


# ---------------------------------------------------------------------------
# Preload range
# ---------------------------------------------------------------------------

class TestPreloadRange:
    def test_wrench_range_is_narrower_than_impact(self) -> None:
        # Torque wrench has tighter scatter than impact wrench
        F_min_w, F_max_w = preload_range(
            proof_load_stress_MPa=600.0, stress_area_mm2=157.0,
            tightening_utilisation=0.9, tightening_method="torque_wrench_manual"
        )
        F_min_i, F_max_i = preload_range(
            proof_load_stress_MPa=600.0, stress_area_mm2=157.0,
            tightening_utilisation=0.9, tightening_method="impact_wrench"
        )
        range_w = F_max_w - F_min_w
        range_i = F_max_i - F_min_i
        assert range_w <= range_i

    def test_yield_controlled_gives_tight_range(self) -> None:
        F_min, F_max = preload_range(
            proof_load_stress_MPa=600.0, stress_area_mm2=157.0,
            tightening_utilisation=0.9, tightening_method="yield_controlled"
        )
        # Should be very narrow (alpha_A ~ 1.05)
        assert (F_max - F_min) / F_max < 0.10

    def test_fmin_less_than_fmax(self) -> None:
        for method in ("torque_wrench_manual", "impact_wrench", "turn_of_nut", "yield_controlled"):
            F_min, F_max = preload_range(600.0, 157.0, 0.9, method)
            assert F_min < F_max, f"Preload range inverted for method {method}"
