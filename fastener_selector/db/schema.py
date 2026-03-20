"""
DDL: CREATE TABLE statements for all reference data.

All tables use ``IF NOT EXISTS`` so re-running is idempotent.
A ``_meta`` table tracks whether seed data has been loaded to avoid
re-seeding on every startup.
"""

from __future__ import annotations

import sqlite3

_DDL = """
-- ─────────────────────────────────────────────────────────────────────────────
-- Meta
-- ─────────────────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS _meta (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

-- ─────────────────────────────────────────────────────────────────────────────
-- Thread geometry  (ISO 261 / ISO 724 / ASME B1.1)
-- ─────────────────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS iso_coarse_pitch (
    nominal_diameter_mm REAL PRIMARY KEY,
    pitch_mm            REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS iso_fine_pitch (
    nominal_diameter_mm REAL NOT NULL,
    pitch_mm            REAL NOT NULL,
    sort_order          INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (nominal_diameter_mm, pitch_mm)
);

-- UNC and UNF unified threads (ASME B1.1)
CREATE TABLE IF NOT EXISTS unified_thread (
    designation  TEXT    NOT NULL,
    series       TEXT    NOT NULL CHECK (series IN ('UNC','UNF')),
    major_dia_in REAL    NOT NULL,
    tpi          REAL    NOT NULL,
    pitch_in     REAL    NOT NULL,
    PRIMARY KEY (designation, series)
);

-- ─────────────────────────────────────────────────────────────────────────────
-- ISO 898-1 bolt property classes
-- ─────────────────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS iso_bolt_class (
    property_class          TEXT    PRIMARY KEY,
    tensile_strength_min_MPa INTEGER NOT NULL,
    tensile_strength_max_MPa INTEGER NOT NULL,  -- 0 = no upper limit
    proof_load_stress_MPa   INTEGER NOT NULL,
    yield_stress_MPa        INTEGER NOT NULL,
    elongation_min_pct      REAL    NOT NULL,
    hardness_min_HV         INTEGER NOT NULL,
    hardness_max_HV         INTEGER NOT NULL,
    hardness_max_HRC        REAL    NOT NULL,
    material_description    TEXT    NOT NULL,
    max_diameter_mm         INTEGER NOT NULL,
    cost_index              REAL    NOT NULL DEFAULT 1.0
);

-- ─────────────────────────────────────────────────────────────────────────────
-- ISO 898-2 nut property classes
-- ─────────────────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS iso_nut_class (
    property_class        TEXT    PRIMARY KEY,
    proof_load_stress_MPa INTEGER NOT NULL,
    hardness_min_HV       INTEGER NOT NULL,
    hardness_max_HV       INTEGER NOT NULL,
    material_description  TEXT    NOT NULL,
    max_diameter_mm       INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS iso_nut_bolt_compat (
    nut_class   TEXT NOT NULL REFERENCES iso_nut_class(property_class),
    bolt_class  TEXT NOT NULL,
    PRIMARY KEY (nut_class, bolt_class)
);

-- ─────────────────────────────────────────────────────────────────────────────
-- ISO 3506-1 stainless steel bolts
-- ─────────────────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS iso_stainless_bolt_class (
    designation             TEXT    PRIMARY KEY,
    steel_group             TEXT    NOT NULL,
    grade                   TEXT    NOT NULL,
    strength_class          TEXT    NOT NULL,
    tensile_strength_min_MPa INTEGER NOT NULL,
    proof_load_stress_MPa   INTEGER NOT NULL,
    yield_stress_MPa        INTEGER NOT NULL,
    elongation_min_pct      REAL    NOT NULL,
    hardness_max_HV         INTEGER NOT NULL,
    material_description    TEXT    NOT NULL,
    cost_index              REAL    NOT NULL DEFAULT 3.5
);

-- ─────────────────────────────────────────────────────────────────────────────
-- ASTM bolt grades
-- ─────────────────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS astm_bolt_grade (
    grade_id                 TEXT    PRIMARY KEY,
    designation              TEXT    NOT NULL,
    astm_standard            TEXT    NOT NULL,
    tensile_strength_min_ksi REAL    NOT NULL,
    proof_load_ksi           REAL    NOT NULL,
    yield_strength_min_ksi   REAL    NOT NULL,
    tensile_strength_min_MPa REAL    NOT NULL,
    proof_load_MPa           REAL    NOT NULL,
    yield_strength_min_MPa   REAL    NOT NULL,
    elongation_min_pct       REAL    NOT NULL,
    reduction_area_min_pct   REAL    NOT NULL,
    hardness_min_HRC         REAL    NOT NULL,
    hardness_max_HRC         REAL    NOT NULL,
    material_description     TEXT    NOT NULL,
    max_diameter_in          REAL    NOT NULL,
    hydrogen_embrittlement_risk INTEGER NOT NULL DEFAULT 0,  -- boolean
    cost_index               REAL    NOT NULL DEFAULT 1.0
);

-- ─────────────────────────────────────────────────────────────────────────────
-- ASTM nut grades
-- ─────────────────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS astm_nut_grade (
    grade_id              TEXT    PRIMARY KEY,
    designation           TEXT    NOT NULL,
    astm_standard         TEXT    NOT NULL,
    proof_load_stress_MPa REAL    NOT NULL,
    hardness_min_HRC      REAL    NOT NULL,
    hardness_max_HRC      REAL    NOT NULL,
    material_description  TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS astm_nut_bolt_compat (
    nut_grade_id   TEXT NOT NULL REFERENCES astm_nut_grade(grade_id),
    bolt_grade_id  TEXT NOT NULL,
    PRIMARY KEY (nut_grade_id, bolt_grade_id)
);

-- ─────────────────────────────────────────────────────────────────────────────
-- SAE bolt grades (J429)
-- ─────────────────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS sae_bolt_grade (
    grade_id                 TEXT    PRIMARY KEY,
    grade                    TEXT    NOT NULL,
    tensile_strength_min_MPa REAL    NOT NULL,
    proof_load_MPa           REAL    NOT NULL,
    yield_strength_min_MPa   REAL    NOT NULL,
    elongation_min_pct       REAL    NOT NULL,
    reduction_area_min_pct   REAL    NOT NULL,
    hardness_min_HRB         REAL    NOT NULL,
    hardness_max_HRC         REAL    NOT NULL,
    material_description     TEXT    NOT NULL,
    min_diameter_in          REAL    NOT NULL,
    max_diameter_in          REAL    NOT NULL,
    hydrogen_embrittlement_risk INTEGER NOT NULL DEFAULT 0,
    cost_index               REAL    NOT NULL DEFAULT 1.0
);

-- ─────────────────────────────────────────────────────────────────────────────
-- SAE nut grades (J995)
-- ─────────────────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS sae_nut_grade (
    grade_id              TEXT    PRIMARY KEY,
    grade                 TEXT    NOT NULL,
    proof_load_stress_MPa REAL    NOT NULL,
    hardness_min_HRB      REAL    NOT NULL,
    hardness_max_HRC      REAL    NOT NULL,
    material_description  TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS sae_nut_bolt_compat (
    nut_grade_id   TEXT NOT NULL REFERENCES sae_nut_grade(grade_id),
    bolt_grade_id  TEXT NOT NULL,
    PRIMARY KEY (nut_grade_id, bolt_grade_id)
);

-- ─────────────────────────────────────────────────────────────────────────────
-- Material properties
-- ─────────────────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS material_property (
    material_key                TEXT    PRIMARY KEY,
    name                        TEXT    NOT NULL,
    young_modulus_MPa           REAL    NOT NULL,
    poisson_ratio               REAL    NOT NULL,
    yield_strength_MPa          REAL    NOT NULL,
    ultimate_strength_MPa       REAL    NOT NULL,
    density_kg_m3               REAL    NOT NULL,
    thermal_expansion_1_K       REAL    NOT NULL,
    thermal_conductivity_W_mK   REAL    NOT NULL,
    hardness_HV                 REAL    NOT NULL,
    galvanic_series_index       INTEGER NOT NULL,
    description                 TEXT    NOT NULL DEFAULT ''
);

-- ─────────────────────────────────────────────────────────────────────────────
-- Corrosion base ratings  (ISO 9223 -- material vs. corrosion category)
-- ─────────────────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS corrosion_base_rating (
    material_key       TEXT NOT NULL,
    corrosion_category TEXT NOT NULL,  -- C1 .. CX
    rating             TEXT NOT NULL,  -- EXCELLENT / GOOD / MARGINAL / NOT_SUITABLE
    PRIMARY KEY (material_key, corrosion_category)
);

-- Coating improvement (number of corrosion categories improved)
CREATE TABLE IF NOT EXISTS coating_improvement (
    coating_type TEXT    PRIMARY KEY,
    improvement  INTEGER NOT NULL DEFAULT 0
);

-- Fluid incompatibility warnings per (material_key, fluid_contact)
CREATE TABLE IF NOT EXISTS fluid_incompatibility (
    material_key  TEXT NOT NULL,
    fluid_contact TEXT NOT NULL,
    warning_text  TEXT NOT NULL,
    PRIMARY KEY (material_key, fluid_contact)
);

-- ─────────────────────────────────────────────────────────────────────────────
-- Temperature reduction factors  (EN 1993-1-2)
-- ─────────────────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS temperature_factor (
    material_group TEXT NOT NULL,   -- 'carbon_steel' | 'ss_austenitic'
    factor_type    TEXT NOT NULL,   -- 'yield' | 'tensile'
    temperature_C  REAL NOT NULL,
    factor         REAL NOT NULL,
    PRIMARY KEY (material_group, factor_type, temperature_C)
);
"""


def create_schema(conn: sqlite3.Connection) -> None:
    """Execute all CREATE TABLE IF NOT EXISTS statements."""
    conn.executescript(_DDL)
    conn.commit()
