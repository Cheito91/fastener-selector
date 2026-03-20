"""
Joint mechanics: stiffness, separation load, and prying action.

References
----------
- VDI 2230:2014  Part 1, Sections 5.2 and 5.3 (bolt and joint stiffness)
- Shigley's Mechanical Engineering Design, 10th ed., Chapter 8.
- Bickford, J.H., "An Introduction to the Design and Behavior of Bolted Joints",
  4th ed., CRC Press.

Bolt stiffness (compliance) delta_S:
  The bolt is modelled as a series of cylindrical elastic elements:

    1/delta_S = sum_i (L_i / (A_i * E_bolt))

  Simplified (uniform shank + threaded section):
    1/delta_S = L_shank / (A_shank * E) + L_thread_grip / (A_s * E)

Clamped joint stiffness delta_P:
  Modelled as a truncated hollow cone (Shigley / VDI frustum model):

    delta_P = (pi * E_c * d * tan(alpha)) /
              ln( (2*L*tan(alpha)+d_w-d_h)(d_w+d_h) /
                  (2*L*tan(alpha)+d_w+d_h)(d_w-d_h) )

  where alpha ~ 30 deg (half-cone angle, empirical VDI recommendation).
"""

from __future__ import annotations

import math

from fastener_selector.core.constants import E_STEEL_MPA

# Half-cone angle for frustum stiffness model [rad]
_HALF_CONE_ANGLE_RAD: float = math.radians(30.0)


# ---------------------------------------------------------------------------
# Bolt axial stiffness
# ---------------------------------------------------------------------------

def bolt_stiffness_N_mm(
    nominal_diameter_mm: float,
    stress_area_mm2: float,
    grip_length_mm: float,
    young_modulus_MPa: float = E_STEEL_MPA,
    thread_engagement_mm: float | None = None,
) -> float:
    """
    Compute the axial stiffness (spring rate) of the bolt / stud.

    The bolt is idealised as two springs in series:
      1. Shank section (full circular cross-section, gross area A_gross)
      2. Threaded section within the grip (stress area A_s)

    If the grip is fully threaded (socket head screw into tapped hole):
        1/k_bolt = L_grip / (A_s * E)

    Parameters
    ----------
    nominal_diameter_mm  : Bolt nominal diameter d [mm].
    stress_area_mm2      : Thread stress area A_s [mm^2].
    grip_length_mm       : Total clamped length L [mm].
    young_modulus_MPa    : Elastic modulus of bolt material E [MPa].
    thread_engagement_mm : Length of thread within grip. If None, assumes
                           min(0.5*d, 0.5*grip) is threaded within grip.

    Returns
    -------
    Stiffness k_bolt [N/mm].
    """
    d = nominal_diameter_mm
    A_gross = (math.pi / 4) * d**2    # Full shank area
    A_s = stress_area_mm2

    if thread_engagement_mm is None:
        L_thread_in_grip = min(0.5 * d, 0.5 * grip_length_mm)
    else:
        L_thread_in_grip = thread_engagement_mm

    L_shank = grip_length_mm - L_thread_in_grip
    if L_shank < 0:
        L_shank = 0.0
        L_thread_in_grip = grip_length_mm

    # Compliance (inverse stiffness) contributions
    compliance = 0.0
    if L_shank > 0:
        compliance += L_shank / (A_gross * young_modulus_MPa)
    if L_thread_in_grip > 0:
        compliance += L_thread_in_grip / (A_s * young_modulus_MPa)

    if compliance <= 0:
        raise ValueError("Bolt compliance is zero; check input dimensions.")
    return 1.0 / compliance


# ---------------------------------------------------------------------------
# Joint (clamped material) stiffness -- VDI frustum model
# ---------------------------------------------------------------------------

def joint_stiffness_N_mm(
    nominal_diameter_mm: float,
    grip_length_mm: float,
    young_modulus_clamped_MPa: float = E_STEEL_MPA,
    clearance_hole_diameter_mm: float | None = None,
    head_bearing_od_mm: float | None = None,
    half_cone_angle_rad: float = _HALF_CONE_ANGLE_RAD,
) -> float:
    """
    Compute the stiffness of the clamped joint using the VDI 2230 frustum model.

    The frustum model compresses a truncated double cone within the clamped plates.
    The formula (Shigley Eq. 8-20, VDI 2230):

        delta_P = (pi * E * d * tan(alpha)) /
                  ln( (l * tan(alpha) + d_w - d_h) * (d_w + d_h) /
                      ((l * tan(alpha) + d_w + d_h) * (d_w - d_h)) )

    where:
        l = total grip length
        d_w = head bearing OD (outer diameter of pressure cone at bolt head face)
        d_h = clearance hole diameter (inner cone diameter)
        alpha = half-cone angle (typically 30 deg for metal-to-metal interfaces)

    Parameters
    ----------
    nominal_diameter_mm          : Bolt nominal diameter d [mm].
    grip_length_mm               : Total clamped length l [mm].
    young_modulus_clamped_MPa    : Young's modulus of the clamped material [MPa].
    clearance_hole_diameter_mm   : d_h [mm]. Defaults to 1.1*d.
    head_bearing_od_mm           : d_w [mm]. Defaults to 1.7*d.
    half_cone_angle_rad          : Cone half-angle [rad]. Typically 30 deg.

    Returns
    -------
    Joint stiffness delta_P [N/mm].
    """
    d = nominal_diameter_mm
    l = grip_length_mm
    d_h = clearance_hole_diameter_mm if clearance_hole_diameter_mm is not None else 1.1 * d
    d_w = head_bearing_od_mm if head_bearing_od_mm is not None else 1.7 * d
    alpha = half_cone_angle_rad

    tan_a = math.tan(alpha)

    numerator = (l * tan_a + d_w - d_h) * (d_w + d_h)
    denominator = (l * tan_a + d_w + d_h) * (d_w - d_h)

    if numerator <= 0 or denominator <= 0 or numerator / denominator <= 0:
        # Fallback: simple cylinder model
        A_eq = (math.pi / 4) * (d_w**2 - d_h**2)
        return young_modulus_clamped_MPa * A_eq / l

    ln_term = math.log(numerator / denominator)
    if ln_term <= 0:
        A_eq = (math.pi / 4) * (d_w**2 - d_h**2)
        return young_modulus_clamped_MPa * A_eq / l

    delta_P = (math.pi * young_modulus_clamped_MPa * d * tan_a) / ln_term
    return delta_P


# ---------------------------------------------------------------------------
# Load introduction factor phi (joint stiffness ratio)
# ---------------------------------------------------------------------------

def load_introduction_factor(
    k_bolt: float,
    k_joint: float,
) -> float:
    """
    Compute the load introduction (force ratio) factor phi:

        phi = k_bolt / (k_bolt + k_joint)

    phi represents the fraction of an external tensile load that is
    carried by the bolt (vs. the reduction in clamping force).

    For a well-designed joint: phi ~ 0.05 -- 0.25 (stiff joint).
    For a soft joint (rubber gasket): phi ~ 0.5 -- 0.9.
    """
    total = k_bolt + k_joint
    if total <= 0:
        raise ValueError("Sum of bolt and joint stiffness must be positive.")
    return k_bolt / total


# ---------------------------------------------------------------------------
# Joint separation / opening load
# ---------------------------------------------------------------------------

def joint_separation_load_N(
    preload_N: float,
    phi: float,
) -> float:
    """
    Compute the minimum external tensile load that causes joint separation
    (loss of clamping force between the clamped components):

        F_sep = F_V / (1 - phi)

    Parameters
    ----------
    preload_N : Assembly preload F_V [N].
    phi       : Load introduction factor.
    """
    if phi >= 1.0:
        return float("inf")
    return preload_N / (1.0 - phi)


# ---------------------------------------------------------------------------
# Prying force (T-stub / prying action)
# ---------------------------------------------------------------------------

def prying_force_N(
    applied_tensile_N: float,
    bolt_to_load_offset_mm: float,
    bolt_to_edge_mm: float,
    flange_thickness_mm: float,
    young_modulus_MPa: float = E_STEEL_MPA,
) -> float:
    """
    Estimate prying force in a bolted T-stub connection per AISC / EC3.

    Prying action amplifies the bolt tensile force. A simplified model:

        Q = (applied * a) / (2 * b) * (3b^2 - a^2) / (3b^2 + a^2)

    For the complete AISC LRFD prying model see Handbook of Steel Construction.
    This function provides a rough order-of-magnitude estimate.

    Parameters
    ----------
    applied_tensile_N       : Applied tensile force on the T-stub [N].
    bolt_to_load_offset_mm  : Distance from bolt centerline to load line [mm] (b).
    bolt_to_edge_mm         : Distance from bolt centerline to flange edge [mm] (a).
    flange_thickness_mm     : Flange plate thickness [mm].
    young_modulus_MPa       : Elastic modulus of the flange material [MPa].

    Returns
    -------
    Estimated prying force Q [N] (additional tension in bolt beyond applied).
    """
    b = bolt_to_load_offset_mm
    a = bolt_to_edge_mm
    t = flange_thickness_mm

    # AISC simplified prying ratio (Table 9-4 approximation)
    if 3 * b**2 + a**2 <= 0:
        return 0.0
    Q = (applied_tensile_N * a) / (2 * b) * (3 * b**2 - a**2) / (3 * b**2 + a**2)
    return max(0.0, Q)
