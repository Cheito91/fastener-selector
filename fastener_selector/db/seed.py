"""
Seed all reference tables from CSV files in the ``data/`` directory.

Each CSV file maps 1-to-1 to a database table (same name, same column order).
``seed_all`` is idempotent: it checks the ``_meta`` table for a ``seeded``
flag and exits early if the data is already present.  Re-running after editing
a CSV requires deleting the database file (or calling ``force=True``).

CSV conventions
---------------
- UTF-8, comma-separated, first row is the header (column names).
- Text fields that contain commas are **not** expected (use semicolons inside
  descriptions instead).  If you do need commas inside a field, wrap the
  value in double-quotes per RFC 4180.
- Boolean fields (hydrogen_embrittlement_risk) use  0 / 1.
- Scientific notation (e.g. ``1.2e-05``) is accepted in numeric columns.

To add a new fastener grade, material, or corrosion rating, just open the
relevant CSV, append a row, and delete the cached database so it is
re-seeded on the next run.
"""

from __future__ import annotations

import csv
import sqlite3
from pathlib import Path

# Absolute path to the CSV data directory (sibling of this file's package)
_DATA_DIR = Path(__file__).parent.parent / "data"


# ─────────────────────────────────────────────────────────────────────────────
# Public entry point
# ─────────────────────────────────────────────────────────────────────────────

def seed_all(conn: sqlite3.Connection, *, force: bool = False) -> None:
    """
    Populate all reference tables from CSV files.  Idempotent unless
    ``force=True``, which re-seeds even if the flag is already set.
    """
    if not force:
        cur = conn.execute("SELECT value FROM _meta WHERE key='seeded'")
        row = cur.fetchone()
        if row and row[0] == "1":
            return

    _load_table(conn, "iso_coarse_pitch",
                "INSERT OR IGNORE INTO iso_coarse_pitch(nominal_diameter_mm,pitch_mm) VALUES(:nominal_diameter_mm,:pitch_mm)")

    _load_table(conn, "iso_fine_pitch",
                "INSERT OR IGNORE INTO iso_fine_pitch(nominal_diameter_mm,pitch_mm,sort_order) VALUES(:nominal_diameter_mm,:pitch_mm,:sort_order)")

    _load_table(conn, "unified_thread",
                "INSERT OR IGNORE INTO unified_thread(designation,series,major_dia_in,tpi,pitch_in) VALUES(:designation,:series,:major_dia_in,:tpi,:pitch_in)")

    _load_table(conn, "iso_bolt_class",
                "INSERT OR IGNORE INTO iso_bolt_class VALUES(:property_class,:tensile_strength_min_MPa,:tensile_strength_max_MPa,:proof_load_stress_MPa,:yield_stress_MPa,:elongation_min_pct,:hardness_min_HV,:hardness_max_HV,:hardness_max_HRC,:material_description,:max_diameter_mm,:cost_index)")

    _load_table(conn, "iso_nut_class",
                "INSERT OR IGNORE INTO iso_nut_class VALUES(:property_class,:proof_load_stress_MPa,:hardness_min_HV,:hardness_max_HV,:material_description,:max_diameter_mm)")

    _load_table(conn, "iso_nut_bolt_compat",
                "INSERT OR IGNORE INTO iso_nut_bolt_compat(nut_class,bolt_class) VALUES(:nut_class,:bolt_class)")

    _load_table(conn, "iso_stainless_bolt_class",
                "INSERT OR IGNORE INTO iso_stainless_bolt_class VALUES(:designation,:steel_group,:grade,:strength_class,:tensile_strength_min_MPa,:proof_load_stress_MPa,:yield_stress_MPa,:elongation_min_pct,:hardness_max_HV,:material_description,:cost_index)")

    _load_table(conn, "astm_bolt_grade",
                "INSERT OR IGNORE INTO astm_bolt_grade VALUES(:grade_id,:designation,:astm_standard,:tensile_strength_min_ksi,:proof_load_ksi,:yield_strength_min_ksi,:tensile_strength_min_MPa,:proof_load_MPa,:yield_strength_min_MPa,:elongation_min_pct,:reduction_area_min_pct,:hardness_min_HRC,:hardness_max_HRC,:material_description,:max_diameter_in,:hydrogen_embrittlement_risk,:cost_index)")

    _load_table(conn, "astm_nut_grade",
                "INSERT OR IGNORE INTO astm_nut_grade VALUES(:grade_id,:designation,:astm_standard,:proof_load_stress_MPa,:hardness_min_HRC,:hardness_max_HRC,:material_description)")

    _load_table(conn, "astm_nut_bolt_compat",
                "INSERT OR IGNORE INTO astm_nut_bolt_compat(nut_grade_id,bolt_grade_id) VALUES(:nut_grade_id,:bolt_grade_id)")

    _load_table(conn, "sae_bolt_grade",
                "INSERT OR IGNORE INTO sae_bolt_grade VALUES(:grade_id,:grade,:tensile_strength_min_MPa,:proof_load_MPa,:yield_strength_min_MPa,:elongation_min_pct,:reduction_area_min_pct,:hardness_min_HRB,:hardness_max_HRC,:material_description,:min_diameter_in,:max_diameter_in,:hydrogen_embrittlement_risk,:cost_index)")

    _load_table(conn, "sae_nut_grade",
                "INSERT OR IGNORE INTO sae_nut_grade VALUES(:grade_id,:grade,:proof_load_stress_MPa,:hardness_min_HRB,:hardness_max_HRC,:material_description)")

    _load_table(conn, "sae_nut_bolt_compat",
                "INSERT OR IGNORE INTO sae_nut_bolt_compat(nut_grade_id,bolt_grade_id) VALUES(:nut_grade_id,:bolt_grade_id)")

    _load_table(conn, "material_property",
                "INSERT OR IGNORE INTO material_property VALUES(:material_key,:name,:young_modulus_MPa,:poisson_ratio,:yield_strength_MPa,:ultimate_strength_MPa,:density_kg_m3,:thermal_expansion_1_K,:thermal_conductivity_W_mK,:hardness_HV,:galvanic_series_index,:description)")

    _load_table(conn, "corrosion_base_rating",
                "INSERT OR IGNORE INTO corrosion_base_rating(material_key,corrosion_category,rating) VALUES(:material_key,:corrosion_category,:rating)")

    _load_table(conn, "coating_improvement",
                "INSERT OR IGNORE INTO coating_improvement(coating_type,improvement) VALUES(:coating_type,:improvement)")

    _load_table(conn, "fluid_incompatibility",
                "INSERT OR IGNORE INTO fluid_incompatibility(material_key,fluid_contact,warning_text) VALUES(:material_key,:fluid_contact,:warning_text)")

    _load_table(conn, "temperature_factor",
                "INSERT OR IGNORE INTO temperature_factor(material_group,factor_type,temperature_C,factor) VALUES(:material_group,:factor_type,:temperature_C,:factor)")

    conn.execute("INSERT OR REPLACE INTO _meta(key,value) VALUES('seeded','1')")
    conn.commit()


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

def _load_table(conn: sqlite3.Connection, table: str, sql: str) -> None:
    """
    Read ``<table>.csv`` from the data directory and bulk-insert into *table*
    using the named-parameter *sql* statement.

    Each CSV row is passed as a dict; values are left as strings and SQLite
    performs implicit coercion to the declared column type.
    """
    csv_path = _DATA_DIR / f"{table}.csv"
    if not csv_path.exists():
        raise FileNotFoundError(
            f"Seed data file not found: {csv_path}\n"
            "Each database table requires a matching CSV in the data/ directory."
        )
    with csv_path.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        conn.executemany(sql, reader)
