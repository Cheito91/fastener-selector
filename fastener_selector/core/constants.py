"""
Physical and engineering constants used throughout the application.

All values are expressed in the SI system unless explicitly noted.

Thread geometry reference data (ISO coarse/fine pitch, UNC/UNF series) is
stored in the SQLite database and accessed via
``fastener_selector.db.repository``.

References
----------
- ISO 898-1:2013  Mechanical properties of fasteners -- Part 1: Bolts, screws and studs
- VDI 2230:2014   Systematic calculation of highly stressed bolted joints
- ISO 724:1993    ISO general-purpose metric screw threads -- Basic dimensions
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# Mathematical / physical constants
# ---------------------------------------------------------------------------

PI: float = 3.141592653589793

#: Standard gravity [m/s^2]
G_STD: float = 9.80665

# ---------------------------------------------------------------------------
# NOTE: ISO_COARSE_PITCH, ISO_FINE_PITCH, UNC_SERIES, UNF_SERIES have been
# migrated to the SQLite database.  Use repository functions:
#
#   from fastener_selector.db.repository import (
#       get_iso_coarse_pitch,
#       get_iso_fine_pitches,
#       get_unified_thread,
#   )
#
# The dict below is intentionally removed.  This comment block is kept for
# searchability during code review.
# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# Default friction coefficients under bolt head and in thread (VDI 2230)
# ---------------------------------------------------------------------------

FRICTION_COEFFICIENT_THREAD_DRY: float = 0.14
FRICTION_COEFFICIENT_HEAD_DRY: float = 0.14
FRICTION_COEFFICIENT_THREAD_LUBRICATED: float = 0.10
FRICTION_COEFFICIENT_HEAD_LUBRICATED: float = 0.10
FRICTION_COEFFICIENT_THREAD_PTFE: float = 0.04
FRICTION_COEFFICIENT_HEAD_PTFE: float = 0.04

# ---------------------------------------------------------------------------
# Tightening factor (alpha_A) per VDI 2230 -- accounts for scatter
# Values for different tightening methods
# ---------------------------------------------------------------------------

TIGHTENING_FACTOR: dict[str, float] = {
    "torque_wrench_manual":   1.6,
    "torque_wrench_pneumatic":1.7,
    "angle_controlled":       1.2,
    "yield_controlled":       1.05,
    "hydraulic_tensioner":    1.05,
    "impact_wrench":          2.5,
}

# ---------------------------------------------------------------------------
# Miscellaneous
# ---------------------------------------------------------------------------

#: Stress area formula constant per ISO 898 (H / 8 = p * sqrt(3) / 16)
ISO_THREAD_HALF_ANGLE_DEG: float = 30.0

#: Young's modulus for carbon steel [MPa]
E_STEEL_MPA: float = 206_000.0

#: Young's modulus for stainless steel [MPa]
E_STAINLESS_MPA: float = 193_000.0

#: Young's modulus for aluminium [MPa]
E_ALUMINIUM_MPA: float = 70_000.0

#: Poisson's ratio for steel
NU_STEEL: float = 0.30
