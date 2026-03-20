"""
Preload and tightening torque calculations per VDI 2230:2014.

The VDI 2230 methodology is the de-facto standard for dimensioning and
verification of high-duty bolted joints. Key quantities:

  F_M    = Assembly preload (mounting force) [N]
  M_A    = Required tightening torque [N*mm]
  alpha_A= Tightening factor (scatter / method uncertainty)
  F_V    = Minimum preload at the joint level = F_M / alpha_A

The tightening torque has two components (VDI 2230 eq. 59):

  M_A = F_M * (0.5 * d_2 * tan(phi + rho') + mu_k * d_km / 2)

Where:
  d_2  = pitch diameter [mm]
  phi  = helix angle = arctan(p / (pi * d_2))
  rho' = thread friction angle = arctan(mu_th / cos(alpha_half))
         (alpha_half = 30 deg for ISO metric thread)
  mu_th= friction coefficient in thread
  mu_k = friction coefficient under head / nut face
  d_km = effective bearing diameter under head / nut = (d_w + d_h) / 2
         d_w = bearing face OD, d_h = clearance hole diameter
"""

from __future__ import annotations

import math

from fastener_selector.core.constants import (
    FRICTION_COEFFICIENT_HEAD_DRY,
    FRICTION_COEFFICIENT_THREAD_DRY,
    ISO_THREAD_HALF_ANGLE_DEG,
    TIGHTENING_FACTOR,
)

# ---------------------------------------------------------------------------
# Helix angle and friction angle
# ---------------------------------------------------------------------------

def helix_angle_rad(pitch_mm: float, pitch_diameter_mm: float) -> float:
    """
    Lead / helix angle of the thread:

        phi = arctan(p / (pi * d_2))
    """
    return math.atan(pitch_mm / (math.pi * pitch_diameter_mm))


def thread_friction_angle_rad(
    friction_coefficient_thread: float,
    half_angle_deg: float = ISO_THREAD_HALF_ANGLE_DEG,
) -> float:
    """
    Effective friction angle in the thread flank:

        rho' = arctan(mu_th / cos(alpha_half))

    For ISO 60 deg threads: alpha_half = 30 deg, cos(30) = sqrt(3)/2 ~ 0.866.
    """
    cos_alpha = math.cos(math.radians(half_angle_deg))
    return math.atan(friction_coefficient_thread / cos_alpha)


# ---------------------------------------------------------------------------
# Tightening torque and preload (VDI 2230)
# ---------------------------------------------------------------------------

def tightening_torque_Nmm(
    preload_N: float,
    pitch_mm: float,
    pitch_diameter_mm: float,
    minor_diameter_mm: float,
    nominal_diameter_mm: float,
    friction_coefficient_thread: float = FRICTION_COEFFICIENT_THREAD_DRY,
    friction_coefficient_head: float = FRICTION_COEFFICIENT_HEAD_DRY,
    clearance_hole_diameter_mm: float | None = None,
    head_bearing_od_mm: float | None = None,
) -> float:
    """
    Calculate the tightening torque required to achieve a given preload,
    per VDI 2230:2014, equations 59 and 60.

    Parameters
    ----------
    preload_N                  : Target assembly preload F_M [N].
    pitch_mm                   : Thread pitch p [mm].
    pitch_diameter_mm          : Pitch diameter d_2 [mm].
    minor_diameter_mm          : Minor diameter d_1 [mm].
    nominal_diameter_mm        : Nominal diameter d [mm].
    friction_coefficient_thread: Coefficient of friction mu_G in the thread flank.
    friction_coefficient_head  : Coefficient of friction mu_K under the head / nut.
    clearance_hole_diameter_mm : Clearance hole diameter d_h [mm]. Defaults to 1.1*d.
    head_bearing_od_mm         : Outer diameter of head bearing face d_w [mm].
                                  Defaults to 1.7*d (approximate for hex bolt).

    Returns
    -------
    Total tightening torque M_A [N*mm].
    """
    if clearance_hole_diameter_mm is None:
        clearance_hole_diameter_mm = 1.1 * nominal_diameter_mm
    if head_bearing_od_mm is None:
        head_bearing_od_mm = 1.7 * nominal_diameter_mm   # ISO hex head approx

    phi = helix_angle_rad(pitch_mm, pitch_diameter_mm)
    rho_prime = thread_friction_angle_rad(friction_coefficient_thread)

    # Effective bearing diameter under head
    d_km = (head_bearing_od_mm + clearance_hole_diameter_mm) / 2.0

    # Thread torque component (VDI 2230 Eq. 59, first term)
    M_thread = preload_N * (pitch_diameter_mm / 2.0) * math.tan(phi + rho_prime)

    # Head / nut face torque component (VDI 2230 Eq. 59, second term)
    M_head = preload_N * friction_coefficient_head * (d_km / 2.0)

    return M_thread + M_head


def preload_from_torque_Nmm(
    torque_Nmm: float,
    pitch_mm: float,
    pitch_diameter_mm: float,
    nominal_diameter_mm: float,
    friction_coefficient_thread: float = FRICTION_COEFFICIENT_THREAD_DRY,
    friction_coefficient_head: float = FRICTION_COEFFICIENT_HEAD_DRY,
    clearance_hole_diameter_mm: float | None = None,
    head_bearing_od_mm: float | None = None,
) -> float:
    """
    Invert the torque equation to find the preload achieved by a given torque.

        F_M = M_A / (0.5 * d_2 * tan(phi + rho') + mu_k * d_km / 2)

    Parameters are the same as tightening_torque_Nmm.
    """
    if clearance_hole_diameter_mm is None:
        clearance_hole_diameter_mm = 1.1 * nominal_diameter_mm
    if head_bearing_od_mm is None:
        head_bearing_od_mm = 1.7 * nominal_diameter_mm

    phi = helix_angle_rad(pitch_mm, pitch_diameter_mm)
    rho_prime = thread_friction_angle_rad(friction_coefficient_thread)
    d_km = (head_bearing_od_mm + clearance_hole_diameter_mm) / 2.0

    K = (pitch_diameter_mm / 2.0) * math.tan(phi + rho_prime) + friction_coefficient_head * (d_km / 2.0)
    if K <= 0:
        raise ValueError("Nut factor K is non-positive; check input parameters.")
    return torque_Nmm / K


# ---------------------------------------------------------------------------
# Nut factor K (simplified formula, practical use)
# ---------------------------------------------------------------------------

def nut_factor(
    pitch_mm: float,
    nominal_diameter_mm: float,
    friction_coefficient_thread: float = FRICTION_COEFFICIENT_THREAD_DRY,
    friction_coefficient_head: float = FRICTION_COEFFICIENT_HEAD_DRY,
    clearance_hole_diameter_mm: float | None = None,
    head_bearing_od_mm: float | None = None,
) -> float:
    """
    Compute the dimensionless nut factor K such that:

        M_A = K * d * F_M

    The nut factor K absorbs all geometric and friction terms.
    Typical values: 0.11 (PTFE/lubricated) to 0.20 (dry / coated).

    Parameters
    ----------
    pitch_mm              : Thread pitch [mm].
    nominal_diameter_mm   : Nominal bolt diameter [mm].
    friction_coefficient_thread : mu_G (thread friction).
    friction_coefficient_head   : mu_K (head bearing friction).
    """
    if clearance_hole_diameter_mm is None:
        clearance_hole_diameter_mm = 1.1 * nominal_diameter_mm
    if head_bearing_od_mm is None:
        head_bearing_od_mm = 1.7 * nominal_diameter_mm

    # Compute torque for a reference preload of 1 N
    M_unit = tightening_torque_Nmm(
        preload_N=1.0,
        pitch_mm=pitch_mm,
        pitch_diameter_mm=nominal_diameter_mm - 0.649519 * pitch_mm,
        minor_diameter_mm=nominal_diameter_mm - 1.226869 * pitch_mm,
        nominal_diameter_mm=nominal_diameter_mm,
        friction_coefficient_thread=friction_coefficient_thread,
        friction_coefficient_head=friction_coefficient_head,
        clearance_hole_diameter_mm=clearance_hole_diameter_mm,
        head_bearing_od_mm=head_bearing_od_mm,
    )
    # K = M / (d * F), and F=1, so K = M / d
    return M_unit / nominal_diameter_mm


# ---------------------------------------------------------------------------
# Minimum and maximum preload considering tightening scatter (VDI 2230)
# ---------------------------------------------------------------------------

def preload_range(
    proof_load_stress_MPa: float,
    stress_area_mm2: float,
    tightening_utilisation: float = 0.90,
    tightening_method: str = "torque_wrench_manual",
) -> tuple[float, float]:
    """
    Return (F_V_min, F_V_max) -- the minimum and maximum assembly preload
    after accounting for tightening scatter.

    Parameters
    ----------
    proof_load_stress_MPa : Proof load stress S_p of the bolt [MPa].
    stress_area_mm2       : Thread stress area A_s [mm^2].
    tightening_utilisation: Fraction of proof load targeted by the tightening
                            procedure (nu: typically 0.70 -- 0.95).
    tightening_method     : Key from TIGHTENING_FACTOR dict.

    Returns
    -------
    (F_V_min, F_V_max) in Newtons.

    The maximum preload must not exceed the proof load capacity:
        F_max <= A_s * S_p

    The minimum preload must be sufficient to maintain clamping and prevent
    joint separation or slip under service loads.
    """
    alpha_A = TIGHTENING_FACTOR.get(tightening_method, 1.6)
    F_proof = proof_load_stress_MPa * stress_area_mm2
    # Target (nominal) assembly preload
    F_M_nom = tightening_utilisation * F_proof
    # Maximum possible preload (upper scatter bound)
    F_M_max = min(F_M_nom * alpha_A, F_proof)
    # Minimum guaranteed preload (lower scatter bound)
    F_M_min = F_M_nom / alpha_A
    return (F_M_min, F_M_max)
