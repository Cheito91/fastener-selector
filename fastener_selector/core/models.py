"""
Core Pydantic data models for the fastener selection engine.

All length dimensions are in millimetres [mm].
All force dimensions are in Newtons [N].
All stress / pressure dimensions are in megapascals [MPa = N/mm^2].
All torque dimensions are in Newton-millimetres [N*mm].
All temperature dimensions are in Celsius [degC].

References
----------
- ISO 898-1:2013  Mechanical properties of fasteners -- bolts, screws, studs
- ISO 898-2:2012  Mechanical properties of fasteners -- nuts
- ISO 3506-1:2020 Fasteners made of austenitic, martensitic and ferritic stainless steel
- VDI 2230:2014   Systematic calculation of highly stressed bolted joints
- ISO 9223:2012   Corrosion of metals -- classification of corrosivity of atmospheres
"""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field, field_validator, model_validator

# ---------------------------------------------------------------------------
# Enumerations
# ---------------------------------------------------------------------------


class ThreadSeries(str, Enum):
    """Thread series designations."""

    ISO_METRIC_COARSE = "ISO_METRIC_COARSE"
    ISO_METRIC_FINE = "ISO_METRIC_FINE"
    UNC = "UNC"
    UNF = "UNF"


class FastenerType(str, Enum):
    """Primary fastener categories per ISO 1891."""

    HEX_BOLT = "HEX_BOLT"
    HEX_CAP_SCREW = "HEX_CAP_SCREW"
    SOCKET_HEAD_CAP_SCREW = "SOCKET_HEAD_CAP_SCREW"
    CARRIAGE_BOLT = "CARRIAGE_BOLT"
    STUD = "STUD"
    HEX_NUT = "HEX_NUT"
    HEAVY_HEX_NUT = "HEAVY_HEX_NUT"
    FLANGE_NUT = "FLANGE_NUT"
    LOCK_NUT = "LOCK_NUT"
    MACHINE_SCREW = "MACHINE_SCREW"
    SET_SCREW = "SET_SCREW"
    ANCHOR_BOLT = "ANCHOR_BOLT"


class LoadType(str, Enum):
    """Nature of the applied load for fatigue classification."""

    STATIC = "static"
    DYNAMIC = "dynamic"
    IMPACT = "impact"
    CYCLIC_FULLY_REVERSED = "cyclic_fully_reversed"


class JointType(str, Enum):
    """
    Connection type determines which capacity formula governs.

    FRICTION  -- slip-critical joint; capacity based on clamping force and slip coefficient.
    BEARING   -- bearing-type joint; capacity based on shear and bearing on bolt shank.
    """

    FRICTION = "friction"
    BEARING = "bearing"


class CorrosionCategory(str, Enum):
    """
    Atmospheric corrosivity categories per ISO 9223:2012.

    C1  -- Very low     (heated indoor environments, very low pollution)
    C2  -- Low          (unheated buildings, low pollution, dry / cold climate)
    C3  -- Medium       (moderate humidity, urban or light industrial atmosphere)
    C4  -- High         (industrial / coastal environment)
    C5  -- Very high    (high-humidity industrial / marine environment)
    CX  -- Extreme      (offshore / aggressive chemical environment)
    """

    C1 = "C1"
    C2 = "C2"
    C3 = "C3"
    C4 = "C4"
    C5 = "C5"
    CX = "CX"


class CoatingType(str, Enum):
    """Surface treatment / coating systems for fasteners."""

    NONE = "none"
    HOT_DIP_GALVANIZED = "hot_dip_galvanized"
    MECHANICAL_GALVANIZED = "mechanical_galvanized"
    ELECTROPLATED_ZINC = "electroplated_zinc"
    ZINC_PHOSPHATE = "zinc_phosphate"
    DACROMET = "dacromet"
    GEOMET = "geomet"
    STAINLESS_PASSIVATED = "stainless_passivated"
    NICKEL_PLATED = "nickel_plated"
    CADMIUM_PLATED = "cadmium_plated"
    PTFE_COATED = "ptfe_coated"
    CERAMIC_COATED = "ceramic_coated"
    BLACK_OXIDE = "black_oxide"


class FluidContact(str, Enum):
    """Fluid environments that may be in contact with the fastener."""

    NONE = "none"
    WATER_FRESH = "water_fresh"
    WATER_SEA = "water_sea"
    OIL = "oil"
    HYDRAULIC_FLUID = "hydraulic_fluid"
    ACID_WEAK = "acid_weak"
    ACID_STRONG = "acid_strong"
    ALKALI = "alkali"
    FUEL = "fuel"
    STEAM = "steam"
    AMMONIA = "ammonia"
    CHLORINE = "chlorine"


class CertificationLevel(str, Enum):
    """Documentation / traceability requirements."""

    STANDARD = "standard"       # Normal commercial fasteners, mill cert optional
    FULL_TRACEABLE = "full"     # Full material certificate (EN 10204 3.1)
    WITNESSED = "witnessed"     # Third-party witnessed test (EN 10204 3.2)


# ---------------------------------------------------------------------------
# Load case
# ---------------------------------------------------------------------------


class LoadCase(BaseModel):
    """
    Applied loading conditions for a single fastener joint.

    For multi-fastener joints the forces are the TOTAL joint forces; the engine
    will distribute them per fastener based on joint geometry.
    """

    axial_force_N: float = Field(
        default=0.0,
        ge=0.0,
        description="Maximum tensile (axial) force on the joint [N]. Must be >= 0.",
    )
    shear_force_N: float = Field(
        default=0.0,
        ge=0.0,
        description="Maximum shear force on the joint [N]. Must be >= 0.",
    )
    bending_moment_Nmm: float = Field(
        default=0.0,
        ge=0.0,
        description="Applied bending moment at the joint [N*mm]. Must be >= 0.",
    )
    load_type: LoadType = Field(
        default=LoadType.STATIC,
        description="Nature of the applied load (static, dynamic, impact, etc.).",
    )
    safety_factor: float = Field(
        default=2.0,
        gt=1.0,
        description=(
            "Overall safety factor to apply to the required capacity. "
            "Typical values: 1.5 (well-defined static) to 3.0 (dynamic / uncertain)."
        ),
    )
    load_ratio_R: float = Field(
        default=0.1,
        ge=-1.0,
        le=1.0,
        description=(
            "Ratio of minimum to maximum cyclic stress (R = sigma_min / sigma_max). "
            "Used for fatigue calculations. R=0 => pulsating tension; R=-1 => fully reversed."
        ),
    )

    @field_validator("safety_factor")
    @classmethod
    def validate_safety_factor(cls, v: float) -> float:
        if v < 1.25:
            raise ValueError(
                f"Safety factor {v} is below the minimum recommended value of 1.25."
            )
        return v


# ---------------------------------------------------------------------------
# Environment
# ---------------------------------------------------------------------------


class Environment(BaseModel):
    """
    Operating environment parameters that influence material and coating selection.

    Corrosion category follows ISO 9223:2012.
    """

    corrosion_category: CorrosionCategory = Field(
        default=CorrosionCategory.C2,
        description="Atmospheric corrosivity category per ISO 9223.",
    )
    temperature_min_C: float = Field(
        default=-20.0,
        description="Minimum service temperature [degC].",
    )
    temperature_max_C: float = Field(
        default=60.0,
        description="Maximum service temperature [degC].",
    )
    fluid_contact: FluidContact = Field(
        default=FluidContact.NONE,
        description="Type of fluid in contact with the fastener.",
    )
    outdoor_exposure: bool = Field(
        default=False,
        description="True if the fastener is exposed to weather (UV, rain, humidity cycles).",
    )
    hydrogen_embrittlement_risk: bool = Field(
        default=False,
        description=(
            "True if the environment poses a hydrogen embrittlement risk "
            "(e.g., acid pickling, cathodic protection, galvanic couples). "
            "High-strength fasteners (> 1000 MPa) are particularly susceptible."
        ),
    )
    galvanic_coupling_risk: bool = Field(
        default=False,
        description=(
            "True if the fastener will be in electrical contact with a dissimilar metal, "
            "potentially creating a galvanic cell."
        ),
    )

    @model_validator(mode="after")
    def validate_temperature_range(self) -> Environment:
        if self.temperature_min_C >= self.temperature_max_C:
            raise ValueError(
                "temperature_min_C must be strictly less than temperature_max_C."
            )
        return self


# ---------------------------------------------------------------------------
# Joint geometry
# ---------------------------------------------------------------------------


class JointGeometry(BaseModel):
    """
    Geometric and configurational parameters of the bolted joint.

    References: VDI 2230, ISO 4762, AISC 360.
    """

    grip_length_mm: float = Field(
        ...,
        gt=0.0,
        description="Total clamped length (sum of clamped material thicknesses) [mm].",
    )
    num_fasteners: int = Field(
        default=1,
        ge=1,
        description="Number of fasteners sharing the applied load.",
    )
    joint_type: JointType = Field(
        default=JointType.BEARING,
        description="Friction (slip-critical) or bearing-type joint.",
    )
    clamped_material: str = Field(
        default="steel",
        description=(
            "Primary material of the clamped components (e.g., 'steel', 'aluminium', "
            "'cast_iron', 'composite'). Used to evaluate joint stiffness and bearing stress."
        ),
    )
    through_bolt: bool = Field(
        default=True,
        description=(
            "True for a through-bolt configuration (bolt + nut). "
            "False for a tapped-hole (screw into threaded plate)."
        ),
    )
    tapped_engagement_length_mm: float | None = Field(
        default=None,
        gt=0.0,
        description=(
            "Thread engagement length in the tapped hole [mm]. "
            "Required when through_bolt=False."
        ),
    )
    washer_under_head: bool = Field(
        default=False,
        description="True if a hardened washer is placed under the bolt head.",
    )
    washer_under_nut: bool = Field(
        default=False,
        description="True if a hardened washer is placed under the nut.",
    )
    slip_coefficient: float = Field(
        default=0.35,
        ge=0.1,
        le=0.6,
        description=(
            "Slip coefficient (Class A=0.35, Class B=0.50) for friction joints per AISC 360."
        ),
    )

    @model_validator(mode="after")
    def validate_tapped_hole(self) -> JointGeometry:
        if not self.through_bolt and self.tapped_engagement_length_mm is None:
            raise ValueError(
                "tapped_engagement_length_mm must be specified when through_bolt=False."
            )
        return self


# ---------------------------------------------------------------------------
# Application requirements
# ---------------------------------------------------------------------------


class ApplicationRequirements(BaseModel):
    """
    High-level application constraints that guide candidate pre-filtering.
    """

    fastener_type: FastenerType | None = Field(
        default=None,
        description="Constrain selection to a specific fastener type. None means any type.",
    )
    thread_series: ThreadSeries = Field(
        default=ThreadSeries.ISO_METRIC_COARSE,
        description="Preferred thread series.",
    )
    diameter_min_mm: float | None = Field(
        default=None,
        gt=0.0,
        description="Minimum acceptable nominal diameter [mm].",
    )
    diameter_max_mm: float | None = Field(
        default=None,
        gt=0.0,
        description="Maximum acceptable nominal diameter [mm].",
    )
    length_min_mm: float | None = Field(
        default=None,
        gt=0.0,
        description="Minimum acceptable fastener length [mm].",
    )
    length_max_mm: float | None = Field(
        default=None,
        gt=0.0,
        description="Maximum acceptable fastener length [mm].",
    )
    preferred_standard: str | None = Field(
        default=None,
        description=(
            "Preferred standard (e.g., 'ISO', 'ASTM', 'SAE', 'DIN'). "
            "None means no preference."
        ),
    )
    coating: CoatingType | None = Field(
        default=None,
        description="Required coating / surface treatment. None means no restriction.",
    )
    certification_level: CertificationLevel = Field(
        default=CertificationLevel.STANDARD,
        description="Required documentation / traceability level.",
    )
    max_cost_index: float | None = Field(
        default=None,
        gt=0.0,
        description=(
            "Relative cost index (1 = carbon steel commercial, higher = more expensive). "
            "Used for economic optimisation when multiple candidates qualify."
        ),
    )

    @model_validator(mode="after")
    def validate_diameter_range(self) -> ApplicationRequirements:
        if (
            self.diameter_min_mm is not None
            and self.diameter_max_mm is not None
            and self.diameter_min_mm >= self.diameter_max_mm
        ):
            raise ValueError("diameter_min_mm must be strictly less than diameter_max_mm.")
        return self


# ---------------------------------------------------------------------------
# Fastener candidate (output model)
# ---------------------------------------------------------------------------


class ThreadGeometry(BaseModel):
    """Computed thread geometry parameters per ISO 724."""

    nominal_diameter_mm: float = Field(..., gt=0.0)
    pitch_mm: float = Field(..., gt=0.0)
    minor_diameter_mm: float = Field(..., gt=0.0)
    pitch_diameter_mm: float = Field(..., gt=0.0)
    stress_area_mm2: float = Field(..., gt=0.0)
    shear_area_per_mm_mm2: float = Field(..., gt=0.0, description="Shear area per mm of engagement [mm^2/mm].")


class FastenerCandidate(BaseModel):
    """
    A fully characterised fastener candidate returned by the selection engine.
    """

    # Identity
    designation: str = Field(..., description="Standard designation (e.g., 'M12 x 1.75 x 60 - 8.8').")
    fastener_type: FastenerType
    standard: str = Field(..., description="Governing standard (e.g., 'ISO 4014', 'ASTM A325').")
    grade: str = Field(..., description="Property class or grade (e.g., '8.8', 'Grade 5').")
    material_description: str = Field(..., description="Material description (e.g., 'Medium carbon steel, quenched and tempered').")
    coating: CoatingType = Field(default=CoatingType.NONE)

    # Thread geometry
    thread: ThreadGeometry

    # Nominal dimensions
    nominal_diameter_mm: float = Field(..., gt=0.0)
    length_mm: float = Field(..., gt=0.0)

    # Material mechanical properties (ISO 898-1 or equivalent)
    proof_load_stress_MPa: float = Field(..., gt=0.0, description="Proof load stress Sp [MPa].")
    yield_strength_MPa: float = Field(..., gt=0.0, description="Minimum 0.2% proof stress Rp0.2 [MPa].")
    tensile_strength_MPa: float = Field(..., gt=0.0, description="Minimum tensile strength Rm [MPa].")
    hardness_HRC_max: float | None = Field(default=None, description="Maximum hardness [HRC]. Relevant for HE susceptibility.")

    # Capacity values computed by the engine
    tensile_capacity_N: float = Field(default=0.0, description="Computed tensile capacity [N].")
    shear_capacity_N: float = Field(default=0.0, description="Computed shear capacity [N].")
    preload_N: float = Field(default=0.0, description="Recommended assembly preload [N].")
    tightening_torque_Nmm: float = Field(default=0.0, description="Recommended tightening torque [N*mm].")

    # Utilisation ratios (<=1.0 means satisfactory)
    utilization_ratio: float = Field(
        default=0.0,
        description="Governing utilisation ratio (max of all failure modes). Must be <= 1.0.",
    )
    tensile_utilization: float = Field(default=0.0)
    shear_utilization: float = Field(default=0.0)
    combined_utilization: float = Field(default=0.0)
    fatigue_utilization: float = Field(default=0.0)

    # Corrosion suitability
    corrosion_suitable: bool = Field(default=True)
    corrosion_notes: str = Field(default="")

    # Warnings and notes
    warnings: list[str] = Field(default_factory=list)
    disqualification_reasons: list[str] = Field(default_factory=list)
    is_qualified: bool = Field(default=True)

    # Economic index
    cost_index: float = Field(
        default=1.0,
        gt=0.0,
        description="Relative cost index (1.0 = standard carbon steel commercial).",
    )


# ---------------------------------------------------------------------------
# Selection input (aggregated request model)
# ---------------------------------------------------------------------------


class SelectionRequest(BaseModel):
    """Aggregated request object passed to SelectionEngine.select()."""

    load: LoadCase
    environment: Environment
    joint: JointGeometry
    requirements: ApplicationRequirements = Field(default_factory=ApplicationRequirements)


# ---------------------------------------------------------------------------
# Selection result
# ---------------------------------------------------------------------------


class SelectionResult(BaseModel):
    """Result object returned by SelectionEngine.select()."""

    request: SelectionRequest
    candidates: list[FastenerCandidate] = Field(default_factory=list)
    total_candidates_evaluated: int = Field(default=0)
    total_qualified: int = Field(default=0)
    governing_failure_mode: str = Field(default="")
    notes: list[str] = Field(default_factory=list)
