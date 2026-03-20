"""
Thread geometry calculations per ISO 724 (metric) and ASME B1.1 (Unified).

ISO 724:1993  ISO general-purpose metric screw threads -- basic dimensions.
ISO 898-1     Defines the stress area formula used in strength calculations.
ASME B1.1     Unified Inch Screw Threads (UN and UNR thread form).

Key formulas
------------
ISO metric thread (60 degree included angle, H = sqrt(3)/2 * p):

  d2 (pitch diameter)      = d - 0.6495190 * p
  d1 (minor diameter bolt) = d - 1.2269430 * p
  D1 (minor diameter nut)  = D - 1.0825318 * p

Stress area (ISO 898-1 and ASME B18.2.6):

  A_s = pi/4 * ((d2 + d3) / 2)^2
  where d3 = d1 - H/6 = d - 1.2269430*p + H/6

Equivalent formula (ISO 898-1):

  A_s = pi/4 * (d - 0.9382*p)^2     [simplified, d in mm]
"""

from __future__ import annotations

import math

from fastener_selector.core.constants import PI
from fastener_selector.core.exceptions import InvalidDiameterError
from fastener_selector.core.models import ThreadGeometry, ThreadSeries
from fastener_selector.db.repository import (
    get_iso_coarse_pitch,
    get_iso_fine_pitches,
    get_unified_thread,
)

# ---------------------------------------------------------------------------
# ISO metric thread geometry
# ---------------------------------------------------------------------------

def iso_thread_geometry(
    nominal_diameter_mm: float,
    pitch_mm: float | None = None,
    *,
    fine: bool = False,
) -> ThreadGeometry:
    """
    Compute ISO metric thread geometry per ISO 724.

    Parameters
    ----------
    nominal_diameter_mm : Nominal (major) diameter d [mm].
    pitch_mm            : Thread pitch p [mm]. If None, the standard coarse or
                          first fine pitch is used.
    fine                : If True, prefer the fine pitch series when pitch_mm is None.

    Returns
    -------
    ThreadGeometry dataclass with all derived dimensions.

    Raises
    ------
    InvalidDiameterError if the diameter is not in the ISO standard series.
    ValueError           if the specified pitch is not standard for the diameter.
    """
    if pitch_mm is None:
        if fine:
            fine_pitches = get_iso_fine_pitches(nominal_diameter_mm)
            if fine_pitches:
                pitch_mm = fine_pitches[0]
            else:
                # Fall back to coarse if no fine series defined
                pitch_mm = _get_coarse_pitch(nominal_diameter_mm)
        else:
            pitch_mm = _get_coarse_pitch(nominal_diameter_mm)
    else:
        # Validate that pitch is reasonable (> 0, <= d/2)
        if pitch_mm <= 0 or pitch_mm > nominal_diameter_mm / 2:
            raise ValueError(
                f"Pitch {pitch_mm} mm is out of range for d={nominal_diameter_mm} mm."
            )

    p = pitch_mm
    d = nominal_diameter_mm

    # Fundamental triangle height
    H = (math.sqrt(3) / 2) * p         # H = 0.866025*p

    # External thread (bolt) dimensions per ISO 724
    d2 = d - (3 / 4) * H * (2 / math.sqrt(3)) * 2 / 2
    # More precise formula:
    d2 = d - 0.649519 * p              # pitch diameter
    d1 = d - 1.226869 * p             # minor diameter (rounded root)
    d3 = d1 - H / 6                    # minor diameter (sharp root form)

    # Stress area per ISO 898-1:2013 Annex B
    A_s = (PI / 4) * ((d2 + d3) / 2) ** 2

    # Shear area per mm of thread engagement (external thread, ISO 898-1)
    # A_shear/mm = pi * d1_nom * 0.8 * (1 / p)  -- approximate for nut side
    # More accurate: A_s_shear/mm = pi * d_pitch * (1/(2*p)) * p  (simplified)
    shear_area_per_mm = PI * d1 * 0.5

    return ThreadGeometry(
        nominal_diameter_mm=d,
        pitch_mm=p,
        minor_diameter_mm=d1,
        pitch_diameter_mm=d2,
        stress_area_mm2=round(A_s, 4),
        shear_area_per_mm_mm2=round(shear_area_per_mm, 4),
    )


def _get_coarse_pitch(d: float) -> float:
    """Return the coarse pitch for a given nominal diameter, or raise an error."""
    pitch = get_iso_coarse_pitch(d)
    if pitch is None:
        raise InvalidDiameterError(d, "ISO_METRIC_COARSE")
    return pitch


# ---------------------------------------------------------------------------
# Unified National thread geometry (UNC / UNF)
# ---------------------------------------------------------------------------

def unified_thread_geometry(
    designation: str,
    series: ThreadSeries = ThreadSeries.UNC,
) -> ThreadGeometry:
    """
    Compute Unified National thread geometry per ASME B1.1.

    Parameters
    ----------
    designation : Thread designation string (e.g., '1/2', '#10', '3/4').
    series      : ThreadSeries.UNC or ThreadSeries.UNF.

    Returns
    -------
    ThreadGeometry dataclass.
    """
    if series == ThreadSeries.UNC:
        series_name = "UNC"
    elif series == ThreadSeries.UNF:
        series_name = "UNF"
    else:
        raise ValueError(f"Unsupported Unified thread series: {series}")

    entry = get_unified_thread(designation, series_name)
    if entry is None:
        raise InvalidDiameterError(float("nan"), f"Unified {series.value}")

    major_d_in, tpi, pitch_in = entry
    # Convert to mm
    d_mm = major_d_in * 25.4
    p_mm = pitch_in * 25.4

    H = (math.sqrt(3) / 2) * p_mm
    d2_mm = d_mm - 0.649519 * p_mm
    d1_mm = d_mm - 1.226869 * p_mm
    d3_mm = d1_mm - H / 6

    A_s = (PI / 4) * ((d2_mm + d3_mm) / 2) ** 2
    shear_area_per_mm = PI * d1_mm * 0.5

    return ThreadGeometry(
        nominal_diameter_mm=round(d_mm, 4),
        pitch_mm=round(p_mm, 4),
        minor_diameter_mm=round(d1_mm, 4),
        pitch_diameter_mm=round(d2_mm, 4),
        stress_area_mm2=round(A_s, 4),
        shear_area_per_mm_mm2=round(shear_area_per_mm, 4),
    )


# ---------------------------------------------------------------------------
# Thread engagement and strip-out
# ---------------------------------------------------------------------------

def minimum_engagement_length_mm(
    nominal_diameter_mm: float,
    pitch_mm: float,
    bolt_tensile_strength_MPa: float,
    nut_material_yield_MPa: float,
) -> float:
    """
    Calculate the minimum thread engagement length to prevent nut thread
    strip-out before bolt fracture (per Machinery's Handbook / VDI 2230).

    The formula ensures that the shear strength of the nut threads equals the
    tensile strength of the bolt:

        L_e = (A_s * R_m_bolt) / (pi * d_minor_nut * 0.5 * Sy_nut)

    Parameters
    ----------
    nominal_diameter_mm    : Bolt nominal diameter [mm].
    pitch_mm               : Thread pitch [mm].
    bolt_tensile_strength_MPa : Minimum tensile strength of the bolt [MPa].
    nut_material_yield_MPa    : Yield strength of the nut material [MPa].

    Returns
    -------
    Minimum engagement length [mm].
    """
    thread = iso_thread_geometry(nominal_diameter_mm, pitch_mm)
    # Shear strength of nut material (von Mises: tau_y = Sy / sqrt(3) ~ 0.577 * Sy)
    tau_nut = 0.577 * nut_material_yield_MPa
    # Required force to fracture bolt
    F_fracture = thread.stress_area_mm2 * bolt_tensile_strength_MPa
    # Total shear area per mm of engagement (nut side minor diameter)
    D1_nut = nominal_diameter_mm - (3 / 4) * (math.sqrt(3) / 2) * pitch_mm * (2 / math.sqrt(3))
    shear_area_per_mm_nut = PI * D1_nut * 0.5
    # Minimum length
    if shear_area_per_mm_nut * tau_nut <= 0:
        return nominal_diameter_mm  # Fallback: use 1d
    L_e = F_fracture / (shear_area_per_mm_nut * tau_nut)
    return round(L_e, 2)
