"""
Unit tests for fastener_selector.calculations.fatigue.

Verifies Goodman, Gerber and Soderberg fatigue criterion implementations.
"""

from __future__ import annotations

import math
import pytest

from fastener_selector.calculations.fatigue import (
    FatigueCriterion,
    FatigueResult,
    bolt_load_amplitude_MPa,
    cyclic_stresses_MPa,
    estimate_bolt_endurance_limit_MPa,
    gerber,
    goodman,
    soderberg,
)


# ---------------------------------------------------------------------------
# Endurance limit estimation
# ---------------------------------------------------------------------------

class TestEnduranceLimitEstimation:
    def test_rolled_threads_higher_endurance(self) -> None:
        Se_rolled = estimate_bolt_endurance_limit_MPa(tensile_strength_MPa=800.0, property_class="8.8", thread_rolled=True)
        Se_cut    = estimate_bolt_endurance_limit_MPa(tensile_strength_MPa=800.0, property_class="8.8", thread_rolled=False)
        assert Se_rolled > Se_cut

    def test_endurance_positive_and_nonzero(self) -> None:
        Se = estimate_bolt_endurance_limit_MPa(tensile_strength_MPa=1000.0, property_class="10.9", thread_rolled=True)
        assert Se > 0.0

    def test_endurance_within_realistic_bounds(self) -> None:
        # For Rm = 800 MPa bolt, Se should be ~50-100 MPa (highly notched)
        Se = estimate_bolt_endurance_limit_MPa(tensile_strength_MPa=800.0, property_class="8.8", thread_rolled=True)
        assert 30.0 < Se < 200.0


# ---------------------------------------------------------------------------
# Cyclic stress decomposition
# ---------------------------------------------------------------------------

class TestCyclicStresses:
    def test_fully_reversed(self) -> None:
        # Fmax = +F, Fmin = -F  → sigma_m = 0, sigma_a = F/As
        As = 157.0
        F = 10_000.0
        sigma_a, sigma_m = cyclic_stresses_MPa(
            F_max_N=F, F_min_N=-F, stress_area_mm2=As
        )
        assert sigma_a == pytest.approx(F / As, rel=1e-6)
        assert sigma_m == pytest.approx(0.0, abs=1e-9)

    def test_pulsating_from_zero(self) -> None:
        # Fmax = F, Fmin = 0  → sigma_m = sigma_a = F/(2*As)
        As = 157.0
        F = 20_000.0
        sigma_a, sigma_m = cyclic_stresses_MPa(
            F_max_N=F, F_min_N=0.0, stress_area_mm2=As
        )
        assert sigma_a == pytest.approx(sigma_m, rel=1e-6)
        assert sigma_a == pytest.approx(F / (2.0 * As), rel=1e-6)

    def test_static_load(self) -> None:
        # Fmax = Fmin = F  → sigma_a = 0, sigma_m = F/As
        As = 84.27
        F = 30_000.0
        sigma_a, sigma_m = cyclic_stresses_MPa(F_max_N=F, F_min_N=F, stress_area_mm2=As)
        assert sigma_a == pytest.approx(0.0, abs=1e-9)
        assert sigma_m == pytest.approx(F / As, rel=1e-6)


# ---------------------------------------------------------------------------
# Goodman criterion
# ---------------------------------------------------------------------------

class TestGoodman:
    def test_safe_combination(self) -> None:
        result = goodman(sigma_a=50.0, sigma_m=200.0, endurance_limit_MPa=100.0, tensile_strength_MPa=800.0, safety_factor=1.0)
        assert result.is_safe is True
        assert result.utilization_ratio < 1.0
        assert result.criterion == FatigueCriterion.GOODMAN

    def test_failure_combination(self) -> None:
        result = goodman(sigma_a=90.0, sigma_m=700.0, endurance_limit_MPa=100.0, tensile_strength_MPa=800.0, safety_factor=1.0)
        assert result.is_safe is False
        assert result.utilization_ratio > 1.0

    def test_utilization_formula(self) -> None:
        Se = 100.0
        Sut = 800.0
        sigma_a = 50.0
        sigma_m = 200.0
        expected_uc = sigma_a / Se + sigma_m / Sut
        result = goodman(sigma_a, sigma_m, endurance_limit_MPa=Se, tensile_strength_MPa=Sut, safety_factor=1.0)
        assert result.utilization_ratio == pytest.approx(expected_uc, rel=1e-5)


# ---------------------------------------------------------------------------
# Gerber criterion
# ---------------------------------------------------------------------------

class TestGerber:
    def test_gerber_less_conservative_than_goodman(self) -> None:
        """Gerber parabola is above the Goodman line → higher allowable → lower UC."""
        kwargs = dict(sigma_a=50.0, sigma_m=300.0, endurance_limit_MPa=100.0, tensile_strength_MPa=800.0, safety_factor=1.0)
        uc_goodman = goodman(**kwargs).utilization_ratio
        uc_gerber  = gerber(**kwargs).utilization_ratio
        assert uc_gerber < uc_goodman

    def test_zero_mean_stress(self) -> None:
        # No mean stress → Gerber UC = sigma_a / Se
        result = gerber(sigma_a=50.0, sigma_m=0.0, endurance_limit_MPa=100.0, tensile_strength_MPa=800.0, safety_factor=1.0)
        assert result.utilization_ratio == pytest.approx(50.0 / 100.0, rel=1e-5)


# ---------------------------------------------------------------------------
# Soderberg criterion
# ---------------------------------------------------------------------------

class TestSoderberg:
    def test_soderberg_most_conservative(self) -> None:
        """Soderberg uses Sy instead of Sut → most conservative of the three."""
        kwargs_base = dict(sigma_a=50.0, sigma_m=250.0, endurance_limit_MPa=100.0, safety_factor=1.0)
        uc_soderberg = soderberg(yield_strength_MPa=640.0, **kwargs_base).utilization_ratio
        uc_goodman   = goodman(tensile_strength_MPa=800.0, **kwargs_base).utilization_ratio
        assert uc_soderberg > uc_goodman

    def test_zero_alternating_stress(self) -> None:
        result = soderberg(sigma_a=0.0, sigma_m=320.0, endurance_limit_MPa=100.0, yield_strength_MPa=640.0, safety_factor=1.0)
        assert result.utilization_ratio == pytest.approx(0.5, rel=1e-5)


# ---------------------------------------------------------------------------
# Bolt load amplitude (stiffness-based)
# ---------------------------------------------------------------------------

class TestBoltLoadAmplitude:
    def test_high_joint_stiffness_reduces_amplitude(self) -> None:
        """Stiffer joint → smaller phi → smaller bolt load amplitude."""
        k_bolt = 500_000.0  # N/mm

        sigma_stiff, _ = bolt_load_amplitude_MPa(
            F_a_N=5000.0, preload_N=50_000.0,
            stress_area_mm2=157.0,
            bolt_stiffness_N_mm=k_bolt,
            joint_stiffness_N_mm=10 * k_bolt,
        )
        sigma_soft, _ = bolt_load_amplitude_MPa(
            F_a_N=5000.0, preload_N=50_000.0,
            stress_area_mm2=157.0,
            bolt_stiffness_N_mm=k_bolt,
            joint_stiffness_N_mm=0.5 * k_bolt,
        )
        assert sigma_stiff < sigma_soft
