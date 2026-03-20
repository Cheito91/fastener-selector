"""
Material mechanical and physical properties for fastener-relevant materials.

Used to evaluate joint stiffness, bearing stress on clamped components, and
galvanic compatibility.

References
----------
- ASME BPVC Section II Part D (material properties)
- Shigley's Mechanical Engineering Design, 10th ed.
- Machinery's Handbook, 31st ed.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class MaterialProperties:
    """
    Mechanical and physical properties of an engineering material.

    All values at room temperature (20 degC) unless noted.
    """

    name: str
    young_modulus_MPa: float          # E [MPa]
    poisson_ratio: float              # nu
    yield_strength_MPa: float         # Fy [MPa]
    ultimate_strength_MPa: float      # Fu [MPa]
    density_kg_m3: float              # rho [kg/m3]
    thermal_expansion_1_K: float      # alpha [1/K]
    thermal_conductivity_W_mK: float  # lambda [W/(m*K)]
    hardness_HV: float                # Vickers hardness
    galvanic_series_index: int        # 1 = most noble (cathodic), higher = more anodic
    description: str = field(default="")


# ---------------------------------------------------------------------------
# Engineering material database  (loaded from SQLite at import time)
# ---------------------------------------------------------------------------

def _load_material_database() -> dict[str, MaterialProperties]:
    from fastener_selector.db.repository import list_materials
    result: dict[str, MaterialProperties] = {}
    for row in list_materials():
        result[row["material_key"]] = MaterialProperties(
            name=row["name"],
            young_modulus_MPa=float(row["young_modulus_MPa"]),
            poisson_ratio=float(row["poisson_ratio"]),
            yield_strength_MPa=float(row["yield_strength_MPa"]),
            ultimate_strength_MPa=float(row["ultimate_strength_MPa"]),
            density_kg_m3=float(row["density_kg_m3"]),
            thermal_expansion_1_K=float(row["thermal_expansion_1_K"]),
            thermal_conductivity_W_mK=float(row["thermal_conductivity_W_mK"]),
            hardness_HV=float(row["hardness_HV"]),
            galvanic_series_index=int(row["galvanic_series_index"]),
            description=row["description"],
        )
    return result


MATERIAL_DATABASE: dict[str, MaterialProperties] = _load_material_database()

