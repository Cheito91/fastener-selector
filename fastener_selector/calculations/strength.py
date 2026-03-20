"""
Fastener strength calculations.

Implements tensile capacity, shear capacity, bearing stress, combined loading
checks, and head/washer bearing stress per:

  - ISO 898-1:2013  Property class system
  - VDI 2230:2014   Bolted joint analysis
  - AISC 360-22     Specification for Structural Steel Buildings
                    (Chapter J, bolt capacity in connections)
  - EN 1993-1-8:2005 Eurocode 3 -- Connections (Table 3.4 bolt resistances)
  - Shigley's Mechanical Engineering Design, 10th ed.

All inputs and outputs are in SI base units:
  - Forces  : Newtons [N]
  - Stresses: MPa [N/mm^2]
  - Lengths : mm
"""

from __future__ import annotations

import math

# ---------------------------------------------------------------------------
# Tensile capacity
# ---------------------------------------------------------------------------

def tensile_capacity(
    stress_area_mm2: float,
    proof_load_stress_MPa: float,
    safety_factor: float = 1.0,
) -> float:
    """
    Return the tensile load capacity of a single fastener [N].

    Based on the proof load stress (conservative; bolt remains elastic):

        F_t = A_s * S_p / SF

    Parameters
    ----------
    stress_area_mm2     : Thread stress area A_s [mm^2].
    proof_load_stress_MPa : Proof load stress S_p [MPa].
    safety_factor       : Design safety factor.
    """
    if safety_factor <= 0:
        raise ValueError("Safety factor must be positive.")
    return (stress_area_mm2 * proof_load_stress_MPa) / safety_factor


def tensile_capacity_yield(
    stress_area_mm2: float,
    yield_strength_MPa: float,
    safety_factor: float = 1.0,
) -> float:
    """
    Tensile capacity based on minimum yield strength (Rp0.2):

        F_t = A_s * Rp0.2 / SF
    """
    return (stress_area_mm2 * yield_strength_MPa) / safety_factor


def tensile_capacity_ultimate(
    stress_area_mm2: float,
    tensile_strength_MPa: float,
    safety_factor: float = 1.0,
) -> float:
    """
    Tensile fracture capacity based on minimum tensile strength (Rm):

        F_t = A_s * Rm / SF
    """
    return (stress_area_mm2 * tensile_strength_MPa) / safety_factor


# ---------------------------------------------------------------------------
# Shear capacity
# ---------------------------------------------------------------------------

def shear_capacity_bolt(
    stress_area_mm2: float,
    tensile_strength_MPa: float,
    safety_factor: float = 1.0,
    shear_plane_in_thread: bool = True,
) -> float:
    """
    Single-shear capacity of a bolt in a bearing-type connection.

    Per AISC 360-22 Section J3.6 and EN 1993-1-8 Table 3.4:
      - If shear plane passes through the threaded portion: F_nv = 0.450 * Rm  (AISC)
      - If shear plane passes through the shank:            F_nv = 0.563 * Rm  (AISC)

    EN 1993-1-8 equivalent:
      - Shear plane through thread: alpha_v = 0.6 for ISO class <= 10.9,  0.5 for 12.9
      - Shear plane through shank:  alpha_v = 0.6

    This implementation uses the AISC approach (conservative).

    Parameters
    ----------
    stress_area_mm2        : Thread stress area A_s [mm^2].
    tensile_strength_MPa   : Minimum tensile strength Rm [MPa].
    safety_factor          : Design safety factor.
    shear_plane_in_thread  : True if the shear plane intersects the threaded length.

    Returns
    -------
    Shear capacity [N].
    """
    alpha_v = 0.450 if shear_plane_in_thread else 0.563
    F_nv = alpha_v * tensile_strength_MPa
    return (stress_area_mm2 * F_nv) / safety_factor


def shear_capacity_slip_critical(
    preload_N: float,
    num_slip_planes: int,
    slip_coefficient: float,
    safety_factor: float = 1.0,
) -> float:
    """
    Shear capacity of a friction-type (slip-critical) bolt per AISC 360-22 J3.8.

        R_n = mu * D_u * h_f * T_b * n_s

    Simplified as:
        F_slip = mu * F_V * n_s / SF

    Parameters
    ----------
    preload_N      : Minimum required bolt preload (clamping force) [N].
    num_slip_planes: Number of faying surfaces (typically 1 or 2).
    slip_coefficient: Class A = 0.35, Class B = 0.50 (AISC Table J3.2).
    safety_factor  : Design safety factor (ASD approach).
    """
    return (slip_coefficient * preload_N * num_slip_planes) / safety_factor


# ---------------------------------------------------------------------------
# Combined loading (tensile + shear)
# ---------------------------------------------------------------------------

def combined_utilization_ratio(
    applied_tensile_N: float,
    applied_shear_N: float,
    tensile_capacity_N: float,
    shear_capacity_N: float,
) -> float:
    """
    Compute the combined tensile + shear utilisation ratio per the AISC / EC3
    interaction formula:

        UC = sqrt( (F_t / R_t)^2 + (F_v / R_v)^2 )

    Must be <= 1.0 for the fastener to be adequate under combined loading.

    For bearing-type connections with reduced tensile capacity under shear,
    EC3 uses:
        F_t_Rd_reduced = 1.4 * F_t_Rd - (1.4 / 1.0) * F_v_Ed / (F_v_Rd)

    This implementation uses the SRSS (square root of sum of squares) interaction
    which is generally accepted and slightly more conservative.
    """
    if tensile_capacity_N <= 0 or shear_capacity_N <= 0:
        raise ValueError("Capacities must be positive.")
    t_ratio = applied_tensile_N / tensile_capacity_N
    v_ratio = applied_shear_N / shear_capacity_N
    return math.sqrt(t_ratio**2 + v_ratio**2)


# ---------------------------------------------------------------------------
# Bearing stress on clamped material
# ---------------------------------------------------------------------------

def bearing_stress_MPa(
    applied_shear_N: float,
    nominal_diameter_mm: float,
    clamped_thickness_mm: float,
) -> float:
    """
    Bearing stress on the clamped material around the bolt hole:

        sigma_b = F_v / (d * t)

    Parameters
    ----------
    applied_shear_N        : Shear force per bolt [N].
    nominal_diameter_mm    : Bolt nominal diameter [mm].
    clamped_thickness_mm   : Thickness of the thinnest element being clamped [mm].
    """
    A_bearing = nominal_diameter_mm * clamped_thickness_mm
    if A_bearing <= 0:
        raise ValueError("Bearing area must be positive.")
    return applied_shear_N / A_bearing


def bearing_capacity_N(
    nominal_diameter_mm: float,
    clamped_thickness_mm: float,
    clamped_material_ultimate_MPa: float,
    safety_factor: float = 1.0,
) -> float:
    """
    Bearing capacity of the clamped material around the bolt hole per AISC 360-22 J3.10.

    For standard holes (no deformation at service load):
        R_n = 2.4 * Fu * d * t

    Parameters
    ----------
    nominal_diameter_mm         : Bolt nominal diameter [mm].
    clamped_thickness_mm        : Thickness of the bearing element [mm].
    clamped_material_ultimate_MPa : Fu of the clamped material [MPa].
    safety_factor               : Design safety factor (ASD: SF = 2.0).
    """
    R_n = 2.4 * clamped_material_ultimate_MPa * nominal_diameter_mm * clamped_thickness_mm
    return R_n / safety_factor


# ---------------------------------------------------------------------------
# Head bearing stress
# ---------------------------------------------------------------------------

def head_bearing_stress_MPa(
    preload_N: float,
    nominal_diameter_mm: float,
    head_bearing_diameter_mm: float,
    hole_diameter_mm: float | None = None,
) -> float:
    """
    Compressive bearing stress under the bolt head or nut face.

    The bearing area is the annular ring between the hole and the bearing diameter:

        A_head = pi/4 * (d_bearing^2 - d_hole^2)

    Parameters
    ----------
    preload_N              : Assembly preload [N].
    nominal_diameter_mm    : Nominal bolt diameter [mm].
    head_bearing_diameter_mm : Diameter of the bearing surface of the head / nut [mm].
    hole_diameter_mm       : Clearance hole diameter [mm]. Defaults to 1.1 * d.
    """
    import math as _math
    d_hole = hole_diameter_mm if hole_diameter_mm is not None else 1.1 * nominal_diameter_mm
    A_head = (_math.pi / 4) * (head_bearing_diameter_mm**2 - d_hole**2)
    if A_head <= 0:
        raise ValueError("Bearing area under head is non-positive; check dimensions.")
    return preload_N / A_head


# ---------------------------------------------------------------------------
# Minimum bolt length determination
# ---------------------------------------------------------------------------

def minimum_bolt_length_mm(
    grip_length_mm: float,
    nominal_diameter_mm: float,
    thread_series: str = "ISO_METRIC_COARSE",
) -> float:
    """
    Estimate the minimum bolt length ensuring adequate thread engagement
    and full grip length.

    Follows the ISO 4014 / ASME B18.2.1 convention:
        L_min = grip + nut_height + washer_stack + thread_protrusion

    Approximate nut heights and protrusion (conservative):
        nut_height     ~ 0.8 * d
        washers        ~ 0.1 * d (x2 for both sides)
        protrusion     ~ 3 thread pitches beyond nut

    Parameters
    ----------
    grip_length_mm        : Total thickness of clamped material [mm].
    nominal_diameter_mm   : Bolt nominal diameter [mm].
    thread_series         : Used for pitch lookup.
    """
    from fastener_selector.db.repository import get_iso_coarse_pitch
    d = nominal_diameter_mm
    p = get_iso_coarse_pitch(d) or d * 0.15
    nut_height = 0.8 * d
    washer_stack = 2 * 0.1 * d
    protrusion = 3 * p
    return grip_length_mm + nut_height + washer_stack + protrusion
