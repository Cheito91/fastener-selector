"""
Repository: query functions for all reference data.

All application code that previously accessed module-level dicts now calls
these functions.  Each function opens no new connection — it uses the
process-wide singleton from ``connection.get_connection()``.

Naming convention
-----------------
    get_*        -- fetch a single record (returns the dataclass or None)
    list_*       -- fetch multiple records (returns a list of dataclasses)
    lookup_*     -- fetch a scalar or simple value (returns built-in type)
"""

from __future__ import annotations

from fastener_selector.db.connection import get_connection


# ─────────────────────────────────────────────────────────────────────────────
# Thread geometry
# ─────────────────────────────────────────────────────────────────────────────

def get_iso_coarse_pitch(nominal_diameter_mm: float) -> float | None:
    """Return the standard coarse pitch [mm] for a metric diameter, or None."""
    conn = get_connection()
    row = conn.execute(
        "SELECT pitch_mm FROM iso_coarse_pitch WHERE nominal_diameter_mm=?",
        (nominal_diameter_mm,),
    ).fetchone()
    return float(row["pitch_mm"]) if row else None


def list_iso_coarse_diameters() -> list[float]:
    """Return all nominal diameters in the ISO coarse series, sorted."""
    conn = get_connection()
    rows = conn.execute(
        "SELECT nominal_diameter_mm FROM iso_coarse_pitch ORDER BY nominal_diameter_mm"
    ).fetchall()
    return [float(r[0]) for r in rows]


def get_iso_fine_pitches(nominal_diameter_mm: float) -> list[float]:
    """
    Return the fine-pitch list for a diameter, ordered by ``sort_order``.
    Returns an empty list if no fine pitches are defined.
    """
    conn = get_connection()
    rows = conn.execute(
        "SELECT pitch_mm FROM iso_fine_pitch "
        "WHERE nominal_diameter_mm=? ORDER BY sort_order",
        (nominal_diameter_mm,),
    ).fetchall()
    return [float(r[0]) for r in rows]


def get_unified_thread(
    designation: str, series: str
) -> tuple[float, float, float] | None:
    """
    Return (major_dia_in, tpi, pitch_in) for a Unified thread designation.

    Parameters
    ----------
    designation : e.g. '1/2', '3/4', '#10'
    series      : 'UNC' or 'UNF'
    """
    conn = get_connection()
    row = conn.execute(
        "SELECT major_dia_in, tpi, pitch_in FROM unified_thread "
        "WHERE designation=? AND series=?",
        (designation, series),
    ).fetchone()
    if row is None:
        return None
    return (float(row["major_dia_in"]), float(row["tpi"]), float(row["pitch_in"]))


def list_unified_thread_designations(series: str) -> list[str]:
    """Return all designations for a Unified thread series."""
    conn = get_connection()
    rows = conn.execute(
        "SELECT designation FROM unified_thread WHERE series=? ORDER BY major_dia_in",
        (series,),
    ).fetchall()
    return [r[0] for r in rows]


# ─────────────────────────────────────────────────────────────────────────────
# ISO standards
# ─────────────────────────────────────────────────────────────────────────────

def get_iso_bolt_class(property_class: str) -> dict | None:
    """Return a dict of ISO 898-1 bolt class properties, or None."""
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM iso_bolt_class WHERE property_class=?",
        (property_class,),
    ).fetchone()
    return dict(row) if row else None


def list_iso_bolt_classes() -> list[dict]:
    """Return all ISO 898-1 bolt classes ordered by tensile strength."""
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM iso_bolt_class ORDER BY tensile_strength_min_MPa"
    ).fetchall()
    return [dict(r) for r in rows]


def get_iso_nut_class(property_class: str) -> dict | None:
    """Return ISO 898-2 nut class properties dict, or None."""
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM iso_nut_class WHERE property_class=?",
        (property_class,),
    ).fetchone()
    if row is None:
        return None
    d = dict(row)
    # Attach compatible bolt classes
    compat = conn.execute(
        "SELECT bolt_class FROM iso_nut_bolt_compat WHERE nut_class=?",
        (property_class,),
    ).fetchall()
    d["compatible_bolt_classes"] = [r[0] for r in compat]
    return d


def list_iso_nut_classes() -> list[dict]:
    conn = get_connection()
    rows = conn.execute("SELECT property_class FROM iso_nut_class").fetchall()
    return [get_iso_nut_class(r[0]) for r in rows]  # type: ignore[misc]


def get_iso_stainless_class(designation: str) -> dict | None:
    """Return ISO 3506-1 stainless bolt class properties, or None."""
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM iso_stainless_bolt_class WHERE designation=?",
        (designation,),
    ).fetchone()
    return dict(row) if row else None


def list_iso_stainless_classes() -> list[dict]:
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM iso_stainless_bolt_class ORDER BY tensile_strength_min_MPa"
    ).fetchall()
    return [dict(r) for r in rows]


# ─────────────────────────────────────────────────────────────────────────────
# ASTM standards
# ─────────────────────────────────────────────────────────────────────────────

def get_astm_bolt_grade(grade_id: str) -> dict | None:
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM astm_bolt_grade WHERE grade_id=?", (grade_id,)
    ).fetchone()
    return dict(row) if row else None


def list_astm_bolt_grades() -> list[dict]:
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM astm_bolt_grade ORDER BY tensile_strength_min_MPa"
    ).fetchall()
    return [dict(r) for r in rows]


def get_astm_nut_grade(grade_id: str) -> dict | None:
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM astm_nut_grade WHERE grade_id=?", (grade_id,)
    ).fetchone()
    if row is None:
        return None
    d = dict(row)
    compat = conn.execute(
        "SELECT bolt_grade_id FROM astm_nut_bolt_compat WHERE nut_grade_id=?",
        (grade_id,),
    ).fetchall()
    d["compatible_bolt_grades"] = [r[0] for r in compat]
    return d


def list_astm_nut_grades() -> list[dict]:
    conn = get_connection()
    rows = conn.execute("SELECT grade_id FROM astm_nut_grade").fetchall()
    return [get_astm_nut_grade(r[0]) for r in rows]  # type: ignore[misc]


# ─────────────────────────────────────────────────────────────────────────────
# SAE standards
# ─────────────────────────────────────────────────────────────────────────────

def get_sae_bolt_grade(grade_id: str) -> dict | None:
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM sae_bolt_grade WHERE grade_id=?", (grade_id,)
    ).fetchone()
    return dict(row) if row else None


def list_sae_bolt_grades() -> list[dict]:
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM sae_bolt_grade ORDER BY tensile_strength_min_MPa"
    ).fetchall()
    return [dict(r) for r in rows]


def get_sae_nut_grade(grade_id: str) -> dict | None:
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM sae_nut_grade WHERE grade_id=?", (grade_id,)
    ).fetchone()
    if row is None:
        return None
    d = dict(row)
    compat = conn.execute(
        "SELECT bolt_grade_id FROM sae_nut_bolt_compat WHERE nut_grade_id=?",
        (grade_id,),
    ).fetchall()
    d["compatible_bolt_grades"] = [r[0] for r in compat]
    return d


def list_sae_nut_grades() -> list[dict]:
    conn = get_connection()
    rows = conn.execute("SELECT grade_id FROM sae_nut_grade").fetchall()
    return [get_sae_nut_grade(r[0]) for r in rows]  # type: ignore[misc]


# ─────────────────────────────────────────────────────────────────────────────
# Material properties
# ─────────────────────────────────────────────────────────────────────────────

def get_material(material_key: str) -> dict | None:
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM material_property WHERE material_key=?", (material_key,)
    ).fetchone()
    return dict(row) if row else None


def list_materials() -> list[dict]:
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM material_property ORDER BY material_key"
    ).fetchall()
    return [dict(r) for r in rows]


# ─────────────────────────────────────────────────────────────────────────────
# Corrosion
# ─────────────────────────────────────────────────────────────────────────────

def get_corrosion_base_rating(
    material_key: str, corrosion_category: str
) -> str | None:
    """Return the base corrosion rating string, or None if not defined."""
    conn = get_connection()
    row = conn.execute(
        "SELECT rating FROM corrosion_base_rating "
        "WHERE material_key=? AND corrosion_category=?",
        (material_key, corrosion_category),
    ).fetchone()
    return row["rating"] if row else None


def get_coating_improvement(coating_type: str) -> int:
    """Return the number of corrosion category steps that a coating provides."""
    conn = get_connection()
    row = conn.execute(
        "SELECT improvement FROM coating_improvement WHERE coating_type=?",
        (coating_type,),
    ).fetchone()
    return int(row["improvement"]) if row else 0


def get_fluid_incompatibility_warning(
    material_key: str, fluid_contact: str
) -> str | None:
    """Return a warning string if material is incompatible with the fluid, else None."""
    conn = get_connection()
    row = conn.execute(
        "SELECT warning_text FROM fluid_incompatibility "
        "WHERE material_key=? AND fluid_contact=?",
        (material_key, fluid_contact),
    ).fetchone()
    return row["warning_text"] if row else None


# ─────────────────────────────────────────────────────────────────────────────
# Temperature factors
# ─────────────────────────────────────────────────────────────────────────────

def get_temperature_factor(
    material_group: str, factor_type: str, temperature_C: float
) -> float:
    """
    Interpolate a temperature reduction factor from the database.

    Parameters
    ----------
    material_group : 'carbon_steel' or 'ss_austenitic'
    factor_type    : 'yield' or 'tensile'
    temperature_C  : Service temperature [degC]
    """
    conn = get_connection()
    rows = conn.execute(
        "SELECT temperature_C, factor FROM temperature_factor "
        "WHERE material_group=? AND factor_type=? ORDER BY temperature_C",
        (material_group, factor_type),
    ).fetchall()

    if not rows:
        return 1.0

    temps = [float(r["temperature_C"]) for r in rows]
    factors = [float(r["factor"]) for r in rows]

    if temperature_C <= temps[0]:
        return factors[0]
    if temperature_C >= temps[-1]:
        return factors[-1]

    for i in range(len(temps) - 1):
        t_lo, t_hi = temps[i], temps[i + 1]
        if t_lo <= temperature_C <= t_hi:
            f_lo, f_hi = factors[i], factors[i + 1]
            return f_lo + (f_hi - f_lo) * (temperature_C - t_lo) / (t_hi - t_lo)
    return 1.0
