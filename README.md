# Fastener Selector

A rigorous engineering tool for the systematic selection of bolts, screws, and nuts
in accordance with international standards (ISO, ASTM, SAE, DIN/EN).

## Overview

Fastener selection is a critical step in mechanical and structural design. An
improperly selected fastener can lead to joint failure, corrosion-induced degradation,
or non-compliance with regulatory requirements. This tool implements the engineering
decision process based on:

- Mechanical load analysis (tensile, shear, combined loading)
- Preload and clamping force calculation (VDI 2230)
- Fatigue life assessment (Goodman / Gerber criteria)
- Material property matching (ISO 898-1, ISO 898-2, ASTM A307, A325, A490, F3125)
- Corrosion and environment compatibility (ISO 9223, ASTM B117)
- Standard thread series (ISO metric, UNC/UNF, ACME)
- Coating and surface treatment selection
- Joint stiffness and compliance analysis

## Supported Standards

| Domain          | Standard                                      |
|-----------------|-----------------------------------------------|
| Metric threads  | ISO 68-1, ISO 261, ISO 262, ISO 724           |
| Bolt properties | ISO 898-1, ISO 898-2, ISO 3506               |
| SAE grades      | SAE J429, SAE J995                            |
| ASTM bolts      | ASTM A307, A325, A354, A449, A490, F3125      |
| Stainless steel | ISO 3506-1 / 3506-2                          |
| Corrosion       | ISO 9223, ISO 9224, ASTM B117                 |
| Tolerances      | ISO 965-1, ISO 965-3                          |
| Tightening      | VDI 2230, ISO 16047                           |
| Structural      | AISC 360, EN 1993-1-8 (Eurocode 3)           |

## Installation

```bash
# Clone the repository
git clone https://github.com/Cheito91/fastener-selector.git
cd fastener-selector

# Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate   # Linux / macOS
.venv\Scripts\activate      # Windows

# Install the package
pip install -e .

# For development
pip install -e ".[dev]"
```

## Quick Start

### Command-line interface

```bash
# Interactive selection wizard
fastener-selector select

# Analyze an existing fastener configuration
fastener-selector analyze --diameter 12 --grade 8.8 --length 60

# List available materials and grades
fastener-selector list-materials

# List available standards
fastener-selector list-standards

# Generate a detailed engineering report
fastener-selector report --output report.txt
```

### Python API

```python
from fastener_selector.selection.engine import SelectionEngine
from fastener_selector.core.models import LoadCase, Environment, JointGeometry

# Define the loading conditions
load = LoadCase(
    axial_force_N=45_000.0,       # 45 kN tensile
    shear_force_N=12_000.0,       # 12 kN shear
    bending_moment_Nm=0.0,
    load_type="dynamic",
    safety_factor=2.5,
)

# Define the environment
env = Environment(
    corrosion_category="C3",      # ISO 9223 medium corrosivity
    temperature_min_C=-20.0,
    temperature_max_C=120.0,
    fluid_contact="oil",
    outdoor_exposure=True,
)

# Define joint geometry
joint = JointGeometry(
    grip_length_mm=45.0,
    num_fasteners=4,
    joint_type="friction",        # or "bearing"
    clamped_material="steel",
)

# Run the selection engine
engine = SelectionEngine()
results = engine.select(load=load, environment=env, joint=joint)

# Inspect the top recommendations
for rank, candidate in enumerate(results.candidates[:3], start=1):
    print(f"Rank {rank}: {candidate.designation}  "
          f"Grade: {candidate.grade}  "
          f"Utilization: {candidate.utilization_ratio:.2%}")
```

## Project Structure

```
fastener-selector/
├── fastener_selector/
│   ├── core/
│   │   ├── models.py          # Pydantic data models (LoadCase, Environment, Fastener, ...)
│   │   ├── constants.py       # Physical and engineering constants
│   │   └── exceptions.py      # Domain-specific exceptions
│   ├── standards/
│   │   ├── iso.py             # ISO metric thread and property class data
│   │   ├── astm.py            # ASTM bolt and stud data
│   │   ├── sae.py             # SAE J429 / J995 grade data
│   │   └── registry.py        # Unified standard registry
│   ├── materials/
│   │   ├── properties.py      # Mechanical and physical material properties
│   │   ├── corrosion.py       # Corrosion compatibility matrix and coatings
│   │   └── temperature.py     # Temperature effects on material properties
│   ├── calculations/
│   │   ├── threads.py         # Thread geometry (ISO 724, Unified)
│   │   ├── strength.py        # Tensile, shear, combined load capacity
│   │   ├── preload.py         # Preload, tightening torque (VDI 2230)
│   │   ├── fatigue.py         # Fatigue life, Goodman / Gerber diagrams
│   │   └── joint.py           # Joint stiffness, separation load, prying
│   ├── selection/
│   │   ├── engine.py          # Core selection algorithm and ranking logic
│   │   ├── filters.py         # Constraint-based candidate filtering
│   │   └── report.py          # Engineering report generation
│   └── cli/
│       ├── main.py            # Typer application entry point
│       ├── prompts.py         # Interactive input prompts
│       └── display.py         # Rich-based terminal output
├── tests/
│   ├── test_models.py
│   ├── test_threads.py
│   ├── test_strength.py
│   ├── test_preload.py
│   ├── test_fatigue.py
│   ├── test_corrosion.py
│   ├── test_selection.py
│   └── test_cli.py
├── docs/
│   ├── engineering_basis.md   # Detailed technical basis and formulas
│   └── examples.md            # Worked engineering examples
├── pyproject.toml
├── requirements.txt
├── requirements-dev.txt
├── LICENSE
└── README.md
```

## Engineering Basis

### Load capacity (ISO 898-1, VDI 2230)

The tensile capacity of a bolt is governed by the stress area:

```
F_t = A_s * R_p0.2 / SF
```

Where `A_s` is the stress area per ISO 724, `R_p0.2` is the 0.2% proof stress,
and `SF` is the safety factor.

Shear capacity per bolt in a bearing-type connection:

```
F_v = 0.6 * A_s * R_m / SF
```

Combined loading uses the von Mises interaction criterion.

### Preload and tightening torque (VDI 2230)

```
F_V = (M_A) / (d_2/2 * tan(phi + rho') + mu_k * d_km/2)
```

Where `M_A` is the tightening torque, `phi` is the helix angle, `rho'` is the
friction angle under head, and `mu_k` is the coefficient of friction under the
bolt head.

### Fatigue assessment (Goodman criterion)

```
sigma_a / sigma_D + sigma_m / R_m <= 1 / SF_fat
```

Where `sigma_a` is stress amplitude, `sigma_D` is the endurance limit,
`sigma_m` is mean stress, and `R_m` is the ultimate tensile strength.

### Corrosion (ISO 9223)

The corrosion category of the environment (C1 to C5 / CX) determines the
acceptable coating systems and material specifications. The tool cross-references
the ISO 9223 classification with coating systems per ISO 12944.

## Contributing

Pull requests are welcome. For major changes, please open an issue first to
discuss the proposed modification.

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/add-acme-thread-support`)
3. Commit your changes following Conventional Commits
4. Open a Pull Request against `main`

## License

MIT License. See [LICENSE](LICENSE) for details.
