"""
Temperature effects on material mechanical properties.

The reduction factors implemented here follow the guidelines of:

- EN 1993-1-2:2005  Eurocode 3 -- Design of steel structures -- Part 1-2:
                    Structural fire design (steel reduction factors)
- ASME BPVC Section II Part D (high-temperature allowables)
- Shigley's Mechanical Engineering Design, 10th ed., Table 6-4

At cryogenic temperatures the behaviour depends strongly on the BCC vs FCC
crystal structure:
  - BCC steels (carbon and low-alloy): ductile-to-brittle transition (DBTT).
    Impact toughness drops sharply below ~-20 degC for standard grades.
  - FCC metals (austenitic SS, aluminium, titanium): generally maintain
    ductility at very low temperatures; no DBTT.

References for cryogenic:
  - ASTM A320   Alloy-steel and stainless steel bolting for low-temperature service
  - ISO 3506    Stainless steel fasteners (suitable for low-T)
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# Yield strength reduction factors  k_y(T) = Fy(T) / Fy_room
# for carbon/alloy steels per EN 1993-1-2 Table 3.2
# ---------------------------------------------------------------------------

_CARBON_STEEL_YIELD_KY: dict[float, float] = {
    20.0:  1.000,
    100.0: 1.000,
    200.0: 1.000,
    300.0: 1.000,
    400.0: 1.000,
    500.0: 0.780,
    600.0: 0.470,
    700.0: 0.230,
    800.0: 0.110,
    900.0: 0.060,
    1000.0: 0.040,
    1100.0: 0.020,
    1200.0: 0.000,
}

# Tensile strength reduction factors k_u(T) = Rm(T) / Rm_room
_CARBON_STEEL_TENSILE_KU: dict[float, float] = {
    20.0:  1.000,
    100.0: 1.000,
    200.0: 1.000,
    300.0: 1.000,
    400.0: 1.000,
    500.0: 0.650,
    600.0: 0.400,
    700.0: 0.200,
    800.0: 0.100,
    900.0: 0.050,
    1000.0: 0.030,
    1100.0: 0.020,
    1200.0: 0.000,
}

# Stainless steel (austenitic) reduction factors per EN 1993-1-2 Annex C
_SS_AUSTENITIC_KY: dict[float, float] = {
    20.0:  1.000,
    100.0: 0.820,
    200.0: 0.680,
    300.0: 0.640,
    400.0: 0.600,
    500.0: 0.540,
    600.0: 0.490,
    700.0: 0.400,
    800.0: 0.270,
    900.0: 0.150,
    1000.0: 0.060,
    1100.0: 0.030,
    1200.0: 0.000,
}

_SS_AUSTENITIC_KU: dict[float, float] = {
    20.0:  1.000,
    100.0: 0.870,
    200.0: 0.770,
    300.0: 0.720,
    400.0: 0.670,
    500.0: 0.580,
    600.0: 0.500,
    700.0: 0.420,
    800.0: 0.310,
    900.0: 0.180,
    1000.0: 0.090,
    1100.0: 0.050,
    1200.0: 0.000,
}


def _interpolate(table: dict[float, float], temperature_C: float) -> float:
    """Linear interpolation within a temperature reduction factor table."""
    temps = sorted(table.keys())
    if temperature_C <= temps[0]:
        return table[temps[0]]
    if temperature_C >= temps[-1]:
        return table[temps[-1]]
    for i in range(len(temps) - 1):
        t_lo, t_hi = temps[i], temps[i + 1]
        if t_lo <= temperature_C <= t_hi:
            f_lo, f_hi = table[t_lo], table[t_hi]
            return f_lo + (f_hi - f_lo) * (temperature_C - t_lo) / (t_hi - t_lo)
    return 1.0


def temperature_yield_factor(
    material_key: str,
    temperature_C: float,
) -> float:
    """
    Return k_y(T): the ratio of yield strength at temperature T to room-temperature yield strength.

    Parameters
    ----------
    material_key  : Key in MATERIAL_DATABASE.
    temperature_C : Service temperature [degC].
    """
    stainless_keys = {"ss_304", "ss_316", "ss_316L", "ss_410"}
    if material_key in stainless_keys:
        return _interpolate(_SS_AUSTENITIC_KY, temperature_C)
    # Titanium and Inconel have their own curves; for now use conservative carbon steel
    return _interpolate(_CARBON_STEEL_YIELD_KY, temperature_C)


def temperature_tensile_factor(
    material_key: str,
    temperature_C: float,
) -> float:
    """
    Return k_u(T): ratio of tensile strength at temperature T to room-temperature value.
    """
    stainless_keys = {"ss_304", "ss_316", "ss_316L", "ss_410"}
    if material_key in stainless_keys:
        return _interpolate(_SS_AUSTENITIC_KU, temperature_C)
    return _interpolate(_CARBON_STEEL_TENSILE_KU, temperature_C)


def check_low_temperature_suitability(
    material_key: str,
    temperature_min_C: float,
) -> tuple[bool, str]:
    """
    Check if a material is suitable for low-temperature service.

    Returns (suitable, message).

    Notes
    -----
    BCC carbon and low-alloy steels undergo ductile-to-brittle transition (DBTT).
    Standard ISO 898-1 grades are qualified down to -20 degC (Charpy 27 J min).
    For lower temperatures, ASTM A320 grades (L7, B8M etc.) must be specified.
    """
    bcc_keys = {
        "carbon_steel_low",
        "carbon_steel_medium",
        "alloy_steel_4140",
        "alloy_steel_4340",
    }
    fcc_keys = {
        "ss_304", "ss_316", "ss_316L",
        "aluminium_6061_T6", "aluminium_2024_T4",
        "titanium_grade5", "inconel_718",
    }

    if material_key in fcc_keys:
        return True, "FCC / HCP material -- no ductile-to-brittle transition expected."

    if material_key in bcc_keys:
        if temperature_min_C < -50.0:
            return False, (
                f"BCC steel '{material_key}' is NOT suitable at {temperature_min_C} degC. "
                "Specify notch-tough grades per ASTM A320 (L7, L7A, L7B, L7C) "
                "or EN 14399-4 with Charpy impact testing at the design temperature."
            )
        if temperature_min_C < -20.0:
            return True, (
                f"BCC steel '{material_key}' near DBTT at {temperature_min_C} degC. "
                "Specify Charpy V-notch impact testing at temperature. "
                "ASTM A320 L7 (alloy steel) or L43 (4340) are suitable."
            )
        return True, f"Material '{material_key}' is suitable at {temperature_min_C} degC."

    # Unknown material -- conservative warning
    return True, f"Material '{material_key}' -- verify low-temperature suitability independently."
