"""
Unit tests for fastener_selector.calculations.strength.

Verifies tensile, shear, combined and bearing capacity calculations
against hand-calculated reference values.
"""

from __future__ import annotations

import math
import pytest

from fastener_selector.calculations.strength import (
    bearing_capacity_N,
    bearing_stress_MPa,
    combined_utilization_ratio,
    shear_capacity_bolt,
    tensile_capacity,
    tensile_capacity_ultimate,
    tensile_capacity_yield,
)


# ---------------------------------------------------------------------------
# Tensile capacity
# ---------------------------------------------------------------------------

class TestTensileCapacity:
    """Reference: M16 ISO 8.8 bolt.
    As = 157 mm^2, Sp = 600 MPa, Rp0.2 = 640 MPa, Rm = 800 MPa.
    """

    AS = 157.0  # mm^2 — stress area M16x2

    def test_proof_load_based(self) -> None:
        # F_t = Sp * As / SF = 600 * 157 / 2 = 47100 N
        Rt = tensile_capacity(self.AS, proof_load_stress_MPa=600.0, safety_factor=2.0)
        assert Rt == pytest.approx(47_100.0, rel=1e-4)

    def test_yield_based(self) -> None:
        # F_t = 640 * 157 / 2 = 50240 N
        Rt = tensile_capacity_yield(self.AS, yield_strength_MPa=640.0, safety_factor=2.0)
        assert Rt == pytest.approx(50_240.0, rel=1e-4)

    def test_ultimate_based(self) -> None:
        # F_t = Rm * As / SF = 800 * 157 / 2 = 62800 N
        Rt = tensile_capacity_ultimate(self.AS, tensile_strength_MPa=800.0, safety_factor=2.0)
        assert Rt == pytest.approx(62_800.0, rel=1e-4)

    def test_safety_factor_scaling(self) -> None:
        Rt_sf2 = tensile_capacity(self.AS, proof_load_stress_MPa=600.0, safety_factor=2.0)
        Rt_sf3 = tensile_capacity(self.AS, proof_load_stress_MPa=600.0, safety_factor=3.0)
        assert Rt_sf2 == pytest.approx(Rt_sf3 * 1.5, rel=1e-4)


# ---------------------------------------------------------------------------
# Shear capacity
# ---------------------------------------------------------------------------

class TestShearCapacity:
    AS = 157.0  # mm^2

    def test_thread_in_shear_plane(self) -> None:
        # alpha_v = 0.450 (thread), Rv = 0.450 * 800 * 157 / 2 = 28260 N
        Rv = shear_capacity_bolt(self.AS, tensile_strength_MPa=800.0, safety_factor=2.0, shear_plane_in_thread=True)
        assert Rv == pytest.approx(28_260.0, rel=1e-4)

    def test_shank_in_shear_plane(self) -> None:
        # alpha_v = 0.563, Rv = 0.563 * 800 * 157 / 2 = 35356.4 N
        Rv = shear_capacity_bolt(self.AS, tensile_strength_MPa=800.0, safety_factor=2.0, shear_plane_in_thread=False)
        assert Rv == pytest.approx(35_356.4, rel=1e-4)

    def test_shank_stronger_than_thread(self) -> None:
        Rv_thread = shear_capacity_bolt(self.AS, 800.0, 2.0, shear_plane_in_thread=True)
        Rv_shank  = shear_capacity_bolt(self.AS, 800.0, 2.0, shear_plane_in_thread=False)
        assert Rv_shank > Rv_thread


# ---------------------------------------------------------------------------
# Combined utilisation (SRSS)
# ---------------------------------------------------------------------------

class TestCombinedUtilization:
    def test_pure_tension(self) -> None:
        # Only tensile load → UC = Ft/Rt
        uc = combined_utilization_ratio(applied_tensile_N=10_000.0, applied_shear_N=0.0, tensile_capacity_N=20_000.0, shear_capacity_N=30_000.0)
        assert uc == pytest.approx(0.50, rel=1e-4)

    def test_pure_shear(self) -> None:
        # Only shear → UC = Fv/Rv
        uc = combined_utilization_ratio(applied_tensile_N=0.0, applied_shear_N=15_000.0, tensile_capacity_N=20_000.0, shear_capacity_N=30_000.0)
        assert uc == pytest.approx(0.50, rel=1e-4)

    def test_combined(self) -> None:
        # SRSS: sqrt((0.5)^2 + (0.5)^2) = sqrt(0.5) ≈ 0.7071
        uc = combined_utilization_ratio(applied_tensile_N=10_000.0, applied_shear_N=15_000.0, tensile_capacity_N=20_000.0, shear_capacity_N=30_000.0)
        assert uc == pytest.approx(math.sqrt(0.5), rel=1e-4)

    def test_overloaded(self) -> None:
        uc = combined_utilization_ratio(applied_tensile_N=25_000.0, applied_shear_N=0.0, tensile_capacity_N=20_000.0, shear_capacity_N=30_000.0)
        assert uc > 1.0


# ---------------------------------------------------------------------------
# Bearing capacity
# ---------------------------------------------------------------------------

class TestBearingCapacity:
    def test_bearing_stress(self) -> None:
        # F=50kN, d=16mm, t=10mm → sigma_b = 50000/(16*10) = 312.5 MPa
        sigma_b = bearing_stress_MPa(applied_shear_N=50_000.0, nominal_diameter_mm=16.0, clamped_thickness_mm=10.0)
        assert sigma_b == pytest.approx(312.5, rel=1e-4)

    def test_bearing_capacity(self) -> None:
        # C_b = 2.4 * Fu * d * t / SF = 2.4 * 400 * 16 * 10 / 2 = 76800 N
        Rb = bearing_capacity_N(
            nominal_diameter_mm=16.0, clamped_thickness_mm=10.0,
            clamped_material_ultimate_MPa=400.0, safety_factor=2.0
        )
        assert Rb == pytest.approx(76_800.0, rel=1e-4)
