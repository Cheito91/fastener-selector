"""
Fatigue life assessment for bolted joints.

Implements the Goodman and Gerber mean-stress correction criteria, as well as
the endurance limit estimation for bolts per ISO 898-1 and FKM Guidelines.

References
----------
- Shigley's Mechanical Engineering Design, 10th ed., Chapter 6.
- FKM-Guidelines "Analytical Strength Assessment", 6th ed., VDMA.
- VDI 2230:2014 Part 1, Section 5.4 (fatigue assessment of bolts).
- Norton, R.L., "Machine Design: An Integrated Approach", 5th ed.
- ISO 898-1:2013 (fatigue class per property class)

Notation (Shigley / standard):
  sigma_a   = stress amplitude                 [MPa]
  sigma_m   = mean stress                      [MPa]
  sigma_max = maximum cyclic stress = sigma_m + sigma_a [MPa]
  sigma_min = minimum cyclic stress = sigma_m - sigma_a [MPa]
  R         = stress ratio = sigma_min / sigma_max
  S_e       = endurance limit (corrected)      [MPa]
  S_ut      = ultimate tensile strength Rm     [MPa]
  S_y       = yield strength Rp0.2             [MPa]

Endurance limit for bolts is significantly lower than for smooth polished
specimens due to the stress concentration at the thread root (Kt ~ 3-6).
Typical values for machined threads (ISO 898-1):
  - ISO 8.8 bolt:  S_e ~ 100 MPa (load amplitude on stress area)
  - ISO 10.9 bolt: S_e ~ 110 MPa
  - ISO 12.9 bolt: S_e ~ 120 MPa
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class FatigueCriterion(str, Enum):
    """Mean-stress correction criterion for fatigue assessment."""

    GOODMAN = "goodman"
    GERBER = "gerber"
    SODERBERG = "soderberg"
    MORROW = "morrow"


@dataclass
class FatigueResult:
    """Result of a fatigue assessment."""

    criterion: FatigueCriterion
    utilization_ratio: float        # Must be < 1.0 for pass
    safety_factor: float            # = 1 / utilization_ratio when SF not applied
    stress_amplitude_MPa: float
    mean_stress_MPa: float
    endurance_limit_corrected_MPa: float
    ultimate_strength_MPa: float
    is_safe: bool
    notes: str


# ---------------------------------------------------------------------------
# Endurance limit estimation
# ---------------------------------------------------------------------------

_BOLT_ENDURANCE_LIMIT_FACTOR: dict[str, float] = {
    # Maps ISO property class to approximate endurance limit factor
    # (fraction of Rm converted to load amplitude on stress area)
    "4.6": 0.12,
    "4.8": 0.12,
    "5.6": 0.12,
    "5.8": 0.12,
    "6.8": 0.12,
    "8.8": 0.125,
    "9.8": 0.125,
    "10.9": 0.130,
    "12.9": 0.100,  # Lower due to higher notch sensitivity at high hardness
}

# FKM thread stress concentration factor for rolled threads (reduced due to
# compressive residual stress from rolling vs cut threads):
_KF_ROLLED_THREAD: float = 3.0
_KF_CUT_THREAD: float = 4.5


def estimate_bolt_endurance_limit_MPa(
    tensile_strength_MPa: float,
    property_class: str | None = None,
    thread_rolled: bool = True,
) -> float:
    """
    Estimate the corrected endurance limit for a bolt (loading on stress area).

    The endurance limit for a notched member is approximated as:

        S_e = (S_e_smooth / K_f) * C_size * C_surface * C_load

    For bolts with rolled threads, the thread root has compressive residual
    stresses, improving fatigue life. This function returns a practical
    empirical estimate aligned with bolt endurance class data.

    Parameters
    ----------
    tensile_strength_MPa : Minimum tensile strength Rm [MPa].
    property_class       : ISO 898-1 property class (e.g., '8.8'). If None,
                           a generic factor is used.
    thread_rolled        : True if threads are roll-formed (better fatigue life).

    Returns
    -------
    Corrected endurance limit S_e [MPa] on the stress area basis.
    """
    # Smooth specimen endurance limit estimate (S_e_smooth ~ 0.5 * Rm for Rm <= 1400 MPa)
    if tensile_strength_MPa <= 1400.0:
        S_e_smooth = 0.5 * tensile_strength_MPa
    else:
        S_e_smooth = 700.0  # Plateaus for very high-strength steels

    # Notch factor
    K_f = _KF_ROLLED_THREAD if thread_rolled else _KF_CUT_THREAD

    # Size and surface correction (conservative for bolt geometry)
    C_size = 0.85
    C_surface = 0.80  # machined threads; not mirror polished

    S_e_corrected = (S_e_smooth / K_f) * C_size * C_surface

    # Override with empirical bolt data if property class is available
    if property_class is not None:
        factor = _BOLT_ENDURANCE_LIMIT_FACTOR.get(property_class)
        if factor is not None:
            S_e_empirical = factor * tensile_strength_MPa
            # Use the lower of derived and empirical (conservative)
            S_e_corrected = min(S_e_corrected, S_e_empirical)

    return round(S_e_corrected, 1)


# ---------------------------------------------------------------------------
# Stress amplitude and mean stress from load case
# ---------------------------------------------------------------------------

def cyclic_stresses_MPa(
    F_max_N: float,
    F_min_N: float,
    stress_area_mm2: float,
) -> tuple[float, float]:
    """
    Compute stress amplitude and mean stress from maximum and minimum cyclic loads.

    Parameters
    ----------
    F_max_N        : Maximum cyclic tensile force on bolt [N].
    F_min_N        : Minimum cyclic tensile force on bolt [N].
    stress_area_mm2: Thread stress area A_s [mm^2].

    Returns
    -------
    (sigma_a, sigma_m) in MPa.
    """
    sigma_max = F_max_N / stress_area_mm2
    sigma_min = F_min_N / stress_area_mm2
    sigma_a = (sigma_max - sigma_min) / 2.0
    sigma_m = (sigma_max + sigma_min) / 2.0
    return sigma_a, sigma_m


# ---------------------------------------------------------------------------
# Goodman criterion
# ---------------------------------------------------------------------------

def goodman(
    sigma_a: float,
    sigma_m: float,
    endurance_limit_MPa: float,
    tensile_strength_MPa: float,
    safety_factor: float = 1.0,
) -> FatigueResult:
    """
    Modified Goodman mean-stress fatigue assessment.

    Criterion:
        sigma_a / S_e + sigma_m / S_ut = 1 / SF

    Utilisation ratio:
        UC = SF * (sigma_a / S_e + sigma_m / S_ut)

    Parameters
    ----------
    sigma_a              : Stress amplitude [MPa].
    sigma_m              : Mean stress [MPa].
    endurance_limit_MPa  : Corrected endurance limit S_e [MPa].
    tensile_strength_MPa : Ultimate tensile strength S_ut [MPa].
    safety_factor        : Design safety factor (applied to the load side).

    Returns
    -------
    FatigueResult dataclass.
    """
    if endurance_limit_MPa <= 0 or tensile_strength_MPa <= 0:
        raise ValueError("Endurance limit and tensile strength must be positive.")
    UC = safety_factor * (sigma_a / endurance_limit_MPa + sigma_m / tensile_strength_MPa)
    SF_actual = 1.0 / (sigma_a / endurance_limit_MPa + sigma_m / tensile_strength_MPa) if (sigma_a > 0 or sigma_m > 0) else float("inf")
    return FatigueResult(
        criterion=FatigueCriterion.GOODMAN,
        utilization_ratio=UC,
        safety_factor=SF_actual,
        stress_amplitude_MPa=sigma_a,
        mean_stress_MPa=sigma_m,
        endurance_limit_corrected_MPa=endurance_limit_MPa,
        ultimate_strength_MPa=tensile_strength_MPa,
        is_safe=(UC <= 1.0),
        notes=(
            "Goodman criterion: sigma_a/Se + sigma_m/Sut <= 1/SF. "
            "Conservative for materials with low scatter in endurance limit."
        ),
    )


# ---------------------------------------------------------------------------
# Gerber criterion
# ---------------------------------------------------------------------------

def gerber(
    sigma_a: float,
    sigma_m: float,
    endurance_limit_MPa: float,
    tensile_strength_MPa: float,
    safety_factor: float = 1.0,
) -> FatigueResult:
    """
    Gerber parabolic mean-stress fatigue criterion.

    Criterion (at failure):
        sigma_a / S_e + (sigma_m / S_ut)^2 = 1

    For design with safety factor SF applied to the load:
        UC = sigma_a / S_e + (sigma_m / S_ut)^2 (normalised at SF=1)

    Note: Gerber is less conservative than Goodman for most ductile metals.
    """
    if endurance_limit_MPa <= 0 or tensile_strength_MPa <= 0:
        raise ValueError("Endurance limit and tensile strength must be positive.")
    lhs = (sigma_a / endurance_limit_MPa) + (sigma_m / tensile_strength_MPa) ** 2
    UC = lhs * safety_factor
    SF_actual = 1.0 / lhs if lhs > 0 else float("inf")
    return FatigueResult(
        criterion=FatigueCriterion.GERBER,
        utilization_ratio=UC,
        safety_factor=SF_actual,
        stress_amplitude_MPa=sigma_a,
        mean_stress_MPa=sigma_m,
        endurance_limit_corrected_MPa=endurance_limit_MPa,
        ultimate_strength_MPa=tensile_strength_MPa,
        is_safe=(UC <= 1.0),
        notes=(
            "Gerber criterion: sigma_a/Se + (sigma_m/Sut)^2 <= 1/SF. "
            "Less conservative than Goodman; more accurate for ductile materials."
        ),
    )


# ---------------------------------------------------------------------------
# Soderberg criterion (most conservative)
# ---------------------------------------------------------------------------

def soderberg(
    sigma_a: float,
    sigma_m: float,
    endurance_limit_MPa: float,
    yield_strength_MPa: float,
    safety_factor: float = 1.0,
) -> FatigueResult:
    """
    Soderberg mean-stress criterion (replaces Sut with Sy -- most conservative).

    Criterion:
        sigma_a / S_e + sigma_m / S_y = 1 / SF
    """
    if endurance_limit_MPa <= 0 or yield_strength_MPa <= 0:
        raise ValueError("Endurance limit and yield strength must be positive.")
    UC = safety_factor * (sigma_a / endurance_limit_MPa + sigma_m / yield_strength_MPa)
    SF_actual = 1.0 / (sigma_a / endurance_limit_MPa + sigma_m / yield_strength_MPa) if (sigma_a > 0 or sigma_m > 0) else float("inf")
    return FatigueResult(
        criterion=FatigueCriterion.SODERBERG,
        utilization_ratio=UC,
        safety_factor=SF_actual,
        stress_amplitude_MPa=sigma_a,
        mean_stress_MPa=sigma_m,
        endurance_limit_corrected_MPa=endurance_limit_MPa,
        ultimate_strength_MPa=yield_strength_MPa,
        is_safe=(UC <= 1.0),
        notes=(
            "Soderberg criterion: sigma_a/Se + sigma_m/Sy <= 1/SF. "
            "Most conservative; suitable for critical safety applications."
        ),
    )


# ---------------------------------------------------------------------------
# Stress amplitude available under preload (VDI 2230)
# ---------------------------------------------------------------------------

def bolt_load_amplitude_MPa(
    F_a_N: float,
    preload_N: float,
    stress_area_mm2: float,
    bolt_stiffness_N_mm: float,
    joint_stiffness_N_mm: float,
) -> tuple[float, float]:
    """
    Compute the actual bolt stress amplitude and mean stress considering
    the joint stiffness distribution (VDI 2230 load introduction factor phi).

    In a preloaded joint, only a fraction of the external tensile load
    increases the bolt force:

        delta_F_bolt = phi_n * F_a
        phi_n = bolt_stiffness / (bolt_stiffness + joint_stiffness)

    The remaining portion (1 - phi_n) * F_a relieves clamping force.

    Parameters
    ----------
    F_a_N              : External cyclic load amplitude on the joint [N].
    preload_N          : Bolt preload F_V [N].
    stress_area_mm2    : Thread stress area A_s [mm^2].
    bolt_stiffness_N_mm: Bolt axial stiffness delta_S [N/mm].
    joint_stiffness_N_mm: Clamped joint stiffness delta_P [N/mm].

    Returns
    -------
    (sigma_a, sigma_m) in MPa.
    """
    phi_n = bolt_stiffness_N_mm / (bolt_stiffness_N_mm + joint_stiffness_N_mm)
    delta_F_bolt = phi_n * F_a_N
    sigma_a = delta_F_bolt / stress_area_mm2
    sigma_m = preload_N / stress_area_mm2
    return sigma_a, sigma_m
