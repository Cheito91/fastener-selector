# Worked Examples

This document provides four engineering examples covering typical fastener
selection scenarios.  Each example shows the design inputs, the governing
calculation, and the recommended fastener family.

---

## Example 1 — Structural Steel Splice Connection

### Problem Statement

A steel splice joint transfers a factored axial tensile force of 200 kN and
a factored shear force of 80 kN through a group of bolts.  The joint is
located indoors (corrosion category C2) in a heated industrial building.

**Design data**

| Parameter | Value |
|---|---|
| Total axial force | 200 000 N |
| Total shear force | 80 000 N |
| Number of fasteners | 8 |
| Grip length | 50 mm |
| Joint type | BEARING |
| Clamped material | Structural steel S275 |
| Temperature range | 0 °C to 60 °C |
| Required safety factor | 2.0 |

**Force per fastener**

$$
F_t = \frac{200\,000}{8} = 25\,000\text{ N}, \qquad
F_v = \frac{80\,000}{8} = 10\,000\text{ N}
$$

### CLI Invocation

```json
{
  "load_case": {
    "axial_force_N": 25000.0,
    "shear_force_N": 10000.0,
    "load_type": "STATIC",
    "safety_factor": 2.0
  },
  "environment": {
    "corrosion_category": "C2",
    "temperature_min_C": 0.0,
    "temperature_max_C": 60.0,
    "fluid_contact": "NONE",
    "outdoor_exposure": false
  },
  "joint_geometry": {
    "grip_length_mm": 50.0,
    "num_fasteners": 8,
    "joint_type": "BEARING",
    "clamped_material": "steel",
    "through_bolt": true,
    "washer_under_head": true,
    "washer_under_nut": true
  },
  "application_requirements": {
    "fastener_type": "HEX_BOLT",
    "thread_series": "METRIC_COARSE",
    "diameter_min_mm": 12.0,
    "diameter_max_mm": 24.0,
    "preferred_standard": "ISO",
    "coating": "NONE",
    "certification_level": "STRUCTURAL"
  }
}
```

Save as `example1.json` and run:

```bash
fastener-selector analyze --input example1.json --output example1_report.txt --top 3
```

### Expected Result

The engine will rank **M16 ISO 8.8** or **M20 ISO 8.8** as the leading
candidates.  For M16 8.8 ($A_s = 157\text{ mm}^2$, $S_p = 600\text{ MPa}$,
$R_m = 800\text{ MPa}$):

$$
R_t = \frac{0.75 \times 800 \times 157}{2} = 47\,100\text{ N} > 25\,000\text{ N} \checkmark
$$

$$
R_v = \frac{0.45 \times 800 \times 157}{2} = 28\,260\text{ N} > 10\,000\text{ N} \checkmark
$$

$$
UC = \sqrt{\left(\frac{25\,000}{47\,100}\right)^2 + \left(\frac{10\,000}{28\,260}\right)^2}
   = \sqrt{0.282 + 0.125} = 0.638
$$

**Recommendation**: M16 ISO 8.8 hex bolt with ISO 8 heavy hex nut and hardened
washers (ISO 7089).  Tighten to the snug-tight condition and confirm with a
calibrated torque wrench.

---

## Example 2 — Pressure Vessel Flange Connection

### Problem Statement

A DN400 PN40 flange (DIN EN 1092-1) requires a bolt group to maintain sealing
under internal pressure.  The joint is outdoors at a chemical plant.

**Design data**

| Parameter | Value |
|---|---|
| Number of bolts | 16 |
| Total bolt axial load (hydrostatic + gasket seating) | 640 000 N |
| Total shear (wind/pipe reaction) | 30 000 N |
| Corrosion category | C4 (industrial, humid) |
| Fluid contact | Acidic process fluid |
| Operating temperature | 20 °C to 250 °C |
| Min. design temperature | −10 °C |
| Certification level | PRESSURE_VESSEL |
| Safety factor | 2.5 |

**Per-bolt forces**

$$
F_t = \frac{640\,000}{16} = 40\,000\text{ N}, \qquad
F_v = \frac{30\,000}{16} = 1\,875\text{ N}
$$

### Key Considerations

1. **Elevated temperature**: At 250 °C, carbon steel yield is reduced to
   ~$0.78 R_{p0.2,20}$ per EN 1993-1-2.  The engine applies $k_y(250) = 0.78$
   automatically.

2. **Acidic fluid + C4**: Plain carbon steel is marginal.  **ISO A2-70 or
   A4-70** stainless steel is the preferred baseline.  The engine will flag
   carbon steel with a corrosion warning.

3. **Low-temperature check**: Down to −10 °C, austenitic stainless passes.
   Carbon steel passes the −20 °C advisory threshold.

4. **Galvanic risk**: If the flange is austenitic stainless, bolts should also
   be stainless to avoid crevice corrosion accelerated by galvanic coupling.

### Recommended fastener

**M24 ISO A4-70** ($A_s = 353\text{ mm}^2$, $R_m = 700\text{ MPa}$).

Effective tensile capacity at 250 °C:

$$
R_t(250) = \frac{0.75 \times (0.78 \times 700) \times 353}{2.5}
         = \frac{0.75 \times 546 \times 353}{2.5}
         \approx 57\,800\text{ N} > 40\,000\text{ N} \checkmark
$$

---

## Example 3 — Automotive Engine Connecting Rod Cap

### Problem Statement

A high-performance engine connecting rod uses bolts that must withstand
fully-reversed fatigue loading under combustion cylinder pressure.

**Design data**

| Parameter | Value |
|---|---|
| Number of bolts | 2 |
| Max tensile load per bolt | 35 000 N |
| Min load per bolt (compression phase) | −5 000 N |
| Load type | FATIGUE |
| Load ratio $R$ | −5000/35000 = −0.143 |
| Safety factor | 3.0 (fatigue) |
| Thread | Metric fine, rolled |
| Preferred grade | SAE G8 or ISO 12.9 |
| Grip | 55 mm |

**Stress range and mean stress** (per bolt, M12 fine thread, $A_s = 92.1\text{ mm}^2$):

$$
\sigma_{\max} = \frac{35\,000}{92.1} = 380\text{ MPa}, \qquad
\sigma_{\min} = \frac{-5\,000}{92.1} = -54\text{ MPa}
$$

$$
\sigma_a = \frac{380 - (-54)}{2} = 217\text{ MPa}, \qquad
\sigma_m = \frac{380 + (-54)}{2} = 163\text{ MPa}
$$

**Goodman check** for ISO 12.9 ($R_m = 1220\text{ MPa}$, $S_e \approx 68\text{ MPa}$
for rolled M12 fine):

$$
UC_{\text{Goodman}} = \frac{217}{68} + \frac{163}{1220} = 3.19 + 0.13 = 3.32
$$

This exceeds 1.0 — the **bolt diameter must increase or the bolt count must
increase** to reduce the stress amplitude.  The engine will disqualify M12
and search larger sizes until a satisfactory candidate is found.

**Outcome**: The engine is expected to recommend **M14 or M16 ISO 12.9 fine thread**
with rolled threads (higher $S_e$) to bring $UC_{\text{Goodman}} < 1.0$.

### Special handling

SAE G8 and ISO 12.9 carry **hydrogen embrittlement risk** flags in the registry.
If the environment includes any electrolytic process (plating, galvanic coupling),
the engine will issue a warning and may disqualify these grades.

---

## Example 4 — Marine Offshore Deck Fitting

### Problem Statement

A pad eye welded to an offshore deck transfers lifting loads to a shackle
whose bolts are exposed to constant seawater spray.

**Design data**

| Parameter | Value |
|---|---|
| Number of bolts | 4 |
| Axial force per bolt | 22 000 N (SLS) |
| Shear force per bolt | 8 000 N |
| Load type | STATIC (with dynamic uplift factor applied upstream) |
| Safety factor | 3.0 (safety-critical, LOLER) |
| Corrosion category | C5 (marine, offshore) |
| Fluid contact | SEAWATER |
| Outdoor, galvanic coupling risk | Yes |
| Temperature | −5 °C to 50 °C |
| Certification | SAFETY_CRITICAL |
| Preferred standard | ISO |
| Preferred coating | Stainless passivated |

### Governing Constraints

1. **C5 + seawater**: Only austenitic stainless steel (A4 grade) or duplex
   stainless is suitable.  A2-70 may pit in prolonged seawater.

2. **Galvanic**: If the pad eye is structural carbon steel, a dielectric
   isolator washer should be specified; the engine will flag galvanic
   incompatibility (large index gap: SS ≈ 9, carbon steel ≈ 4).

3. **Safety-critical**: Certification level triggers a note in the report
   recommending third-party inspection and material certification documents
   (mill certificate, EN 10204 3.1 minimum).

4. **Low temperature**: Down to −5 °C — austenitic SS passes without
   restriction.

### Expected Recommendation

**M16 or M20 ISO A4-70** (or A4-80 for higher utilisation), passivated,
with documentation to EN 10204 Type 3.1.

```bash
fastener-selector select
# Follow the wizard prompts to enter the data above
```

Sample report excerpt:

```
================================================================================
FASTENER SELECTION REPORT
Fastener Selector v1.0.0
================================================================================

DESIGN INPUT SUMMARY
...

SELECTION PROCESS SUMMARY
  Candidates evaluated : 432
  Qualified candidates : 12
  Governing failure     : tensile_utilization

FORCE DEMAND PER FASTENER
  Axial tensile force   :  22 000.0 N
  Shear force           :   8 000.0 N
  Safety factor         :    3.00

TOP 3 QUALIFIED CANDIDATES
--------------------------------------------------------------------------------
Rank  1 — M20 ISO A4-70  (ISO / A4-70)
  Nominal diameter        :  20.0 mm
  Length                  :  65.0 mm
  Tensile capacity        :  36 940 N      Ft / Rt = 0.596
  Shear capacity          :  16 623 N      Fv / Rv = 0.481
  Combined UC             :  0.764
  Corrosion suitability   : Suitable (EXCELLENT)
  Assembly preload FV     :  88 357 N
  Tightening torque MA    : 294 520 N.mm  (294.5 N.m)
  Cost index              :   5.5
```
