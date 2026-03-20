# Engineering Basis

This document provides the theoretical foundation and standard references for
all calculations performed by **fastener-selector**.

---

## 1. Thread Geometry — ISO 724 / ASME B1.1

### 1.1 Metric Coarse and Fine Threads (ISO 724:1993)

For a metric thread with nominal diameter $d$ and pitch $p$:

| Parameter | Formula |
|---|---|
| Fundamental triangle height | $H = \frac{\sqrt{3}}{2} p$ |
| Pitch diameter | $d_2 = d - 0.649\,519\,p$ |
| Minor diameter (internal) | $d_1 = d - 1.226\,869\,p$ |
| Root diameter | $d_3 = d_1 - \frac{H}{6}$ |

**Tensile stress area** per ISO 898-1 Annex A:

$$
A_s = \frac{\pi}{4} \left(\frac{d_2 + d_3}{2}\right)^2
$$

### 1.2 Unified Inch Threads (ASME B1.1)

For UNC/UNF threads with designation $(d_{\text{in}}, n_{\text{tpi}})$:

$$p_{\text{in}} = \frac{1}{n_{\text{tpi}}}, \quad
d_{2,\text{in}} = d_{\text{in}} - 0.649\,519\,p_{\text{in}}, \quad
d_{3,\text{in}} = d_{\text{in}} - 1.226\,869\,p_{\text{in}} - \frac{H}{6}
$$

Stress areas are converted to mm² by multiplying by $645.16 \text{ mm}^2/\text{in}^2$.

### 1.3 Minimum Thread Engagement

The minimum engagement length to prevent nut thread stripping before bolt tensile
fracture is derived from shear area equivalence:

$$
L_{e,\min} = \frac{A_s \cdot R_m^{\text{bolt}}}{0.577 \cdot \pi \cdot d \cdot \frac{p}{2} \cdot R_{p0.2}^{\text{nut}}}
$$

---

## 2. Mechanical Strength Calculations

### 2.1 Tensile Capacity

Three limit states are evaluated, and the governing (minimum) is used:

| Limit state | Expression |
|---|---|
| Proof load | $R_t = \dfrac{S_p \cdot A_s}{\gamma_M}$ |
| Yield | $R_t = \dfrac{R_{p0.2} \cdot A_s}{\gamma_M}$ |
| Ultimate (AISC 360-22 J3-1) | $R_t = \dfrac{0.75 \cdot R_m \cdot A_s}{\gamma_M}$ |

where $\gamma_M$ is the safety factor.

### 2.2 Shear Capacity

Per AISC 360-22 J3-1 / EN 1993-1-8 §3.6:

$$
R_v = \frac{\alpha_v \cdot R_m \cdot A_s}{\gamma_M}
$$

| Shear plane location | $\alpha_v$ |
|---|---|
| Thread in shear plane | 0.450 |
| Shank in shear plane | 0.563 |

### 2.3 Combined Tension and Shear

Square-root-of-the-sum-of-squares (SRSS) interaction:

$$
UC_{\text{combined}} = \sqrt{\left(\frac{F_t}{R_t}\right)^2 + \left(\frac{F_v}{R_v}\right)^2} \leq 1.0
$$

### 2.4 Bearing Capacity (plate/member)

Per AISC 360-22 J3-6:

$$
R_b = \frac{2.4 \cdot F_u \cdot d \cdot t_p}{\gamma_M}
$$

---

## 3. Preload and Tightening Torque — VDI 2230

### 3.1 Assembly Preload Range

For a tightening method with scatter factor $\alpha_A$:

$$
F_{V,\min} = \frac{F_{V,\max}}{\alpha_A}, \qquad F_{V,\max} = \nu \cdot S_p \cdot A_s
$$

where $\nu$ is the utilisation factor (typically 0.75–0.90) and $\alpha_A$ depends on
the tightening method:

| Method | $\alpha_A$ |
|---|---|
| Torque-controlled wrench | 1.60 |
| Turn-of-nut | 1.25 |
| Yield-controlled | 1.05 |
| Impact wrench | 1.70 |
| Angle-controlled with pre-torque | 1.20 |
| Heat tightening | 1.10 |

### 3.2 VDI 2230 Tightening Torque (Equation 59)

$$
M_A = F_M \left[
  \frac{d_2}{2} \tan\!\left(\psi + \varrho'\right)
  + \mu_h \frac{d_w + d_h}{4}
\right]
$$

where:

- $\psi = \arctan\!\left(\dfrac{p}{\pi d_2}\right)$ — helix angle
- $\varrho' = \arctan\!\left(\dfrac{\mu_t}{\cos\alpha'}\right)$ — reduced friction angle ($\alpha' = 30°$ for 60° thread)
- $d_w$, $d_h$ — outer and inner bearing diameters of head/washer
- $\mu_t$, $\mu_h$ — thread and bearing surface friction coefficients

Alternatively, using the nut factor $K$:

$$
M_A = K \cdot d \cdot F_M
$$

---

## 4. Joint Stiffness — VDI 2230 Frustum Model

### 4.1 Bolt Compliance (Series Model)

$$
\delta_s = \frac{1}{k_s} = \frac{L_{\text{shank}}}{E_s A_s} + \frac{L_{\text{thread}}}{E_s A_s}
$$

### 4.2 Clamped Member Stiffness (Rotscher's Pressure Cone)

Per VDI 2230 Eq. 22:

$$
k_p = \frac{\pi E_c \cdot d \tan\alpha}
{
  \ln\!\left(
    \frac{(d_w - d_h)(d_w + d_h \cdot k_r)}{(d_w + d_h)(d_w - d_h \cdot k_r)}
  \right)
}
$$

where $\alpha = 30°$ (half-cone angle) and $k_r = e^{(d \tan\alpha)/L}$.

### 4.3 Load Introduction Factor

$$
\phi = \frac{k_s}{k_s + k_p}
$$

The additional bolt force due to external load $F_A$:

$$
\Delta F_s = \phi \cdot F_A
$$

### 4.4 Joint Separation Load

The clamped joint opens when the residual clamp force reaches zero:

$$
F_{\text{sep}} = \frac{F_{V,\min}}{1 - \phi}
$$

---

## 5. Fatigue Assessment

### 5.1 Bolt Endurance Limit Estimation

Following the Shigley/Mischke approach adapted for threaded fasteners:

$$
S_e = K_f^{-1} \cdot C_{\text{size}} \cdot C_{\text{surface}} \cdot 0.5 R_m
$$

| Parameter | Typical value |
|---|---|
| $K_f$ (rolled threads) | 3.0 |
| $K_f$ (cut threads) | 4.5 |
| $C_{\text{size}}$ | 0.85 |
| $C_{\text{surface}}$ | 0.80 |

### 5.2 Modified Goodman Criterion

$$
\frac{\sigma_a}{S_e} + \frac{\sigma_m}{R_m} = \frac{1}{\gamma_f} \leq 1.0
$$

### 5.3 Gerber Parabola

$$
\frac{\sigma_a}{S_e} + \left(\frac{\sigma_m}{R_m}\right)^2 = \frac{1}{\gamma_f}
$$

### 5.4 Soderberg Criterion (most conservative)

$$
\frac{\sigma_a}{S_e} + \frac{\sigma_m}{R_{p0.2}} = \frac{1}{\gamma_f}
$$

### 5.5 Effective Bolt Stress Amplitude

Using the compliance ratio:

$$
\sigma_a = \frac{\phi \cdot F_A}{2 A_s}
$$

where $F_A = F_{\max} - F_{\min}$ is the external load range and $\phi$ is the load
introduction factor from §4.3.

---

## 6. Corrosion Assessment — ISO 9223 / ISO 12944

### 6.1 Corrosion Categories

| Category | Environment description |
|---|---|
| C1 | Indoor, heated, very low humidity |
| C2 | Low: rural / indoor with occasional condensation |
| C3 | Medium: urban, industrial, moderate humidity |
| C4 | High: industrial, coastal, high humidity |
| C5 | Very high: marine, offshore, severe industrial |
| CX | Extreme: offshore, aggressive chemical environments |
| IM | Immersed in freshwater or seawater |

### 6.2 Material Suitability Rating Scale

| Rating | Description |
|---|---|
| EXCELLENT | Fully suitable for environment, no restrictions |
| GOOD | Suitable with normal inspection intervals |
| MARGINAL | Suitable with enhanced inspection; consider alternatives |
| NOT_SUITABLE | Material not suitable; must substitute or add protection |

### 6.3 Coating Improvement Factors

Coatings can effectively improve the equivalent corrosion resistance by
one or more categories. Hot-dip galvanising (HDG) provides ~2 category
improvement but is **restricted for bolts with $R_m > 1000$ MPa** due to
hydrogen embrittlement risk during the zinc bath process.

Electroplated zinc is **restricted for $R_m \geq 1040$ MPa** (risk of
hydrogen uptake during plating) per DIN EN ISO 4042 recommendation.

### 6.4 Galvanic Compatibility

The galvanic series index ($1 = $ most anodic, $10 = $ most cathodic) is used
to assess galvanic coupling risk:

| Index gap | Status |
|---|---|
| $\leq 1$ | OK |
| $2–3$ | WARNING — inspect regularly |
| $\geq 4$ | CRITICAL — likely rapid corrosion of anode |

---

## 7. Temperature Effects — EN 1993-1-2

### 7.1 Yield and Tensile Strength Reduction Factors

Strength at elevated temperature is reduced by the factors $k_y(T)$ and $k_u(T)$
tabulated in EN 1993-1-2 §3.2.1 (carbon steel) and §3.3.1 (stainless steel):

$$
R_{p0.2}(T) = k_y(T) \cdot R_{p0.2,20}, \qquad R_m(T) = k_u(T) \cdot R_{m,20}
$$

Intermediate temperatures use linear interpolation between table entries.

### 7.2 Low-Temperature Ductile-to-Brittle Transition

BCC (body-centred cubic) materials — carbon steel, ferritic stainless —
transition from ductile to brittle fracture at low temperature.

| Material class | Advisory below | Rejection below |
|---|---|---|
| Carbon steel (BCC) | −20 °C | −50 °C |
| Ferritic stainless (BCC) | −40 °C | −60 °C |
| Austenitic stainless (FCC) | No restriction | No restriction |
| Aluminium alloys (FCC) | No restriction | No restriction |

---

## 8. Hydrogen Embrittlement

Hydrogen embrittlement (HE) is a **delayed fracture mechanism** affecting
high-strength steel fasteners exposed to nascent hydrogen:

- **Threshold**: $R_m \geq 1000$ MPa or HRC $\geq 39$ indicates susceptibility
  per ISO 898-1 and ASTM F1940/F2408.
- **Risk sources**: electroplating baths, acid pickling, cathodic protection,
  hydrogen service, galvanic coupling with aluminium or zinc.
- **Rejected grades** in HE-risk environments: grades with $R_m > 1200$ MPa
  (ISO 12.9, ASTM A354-BD, A490, F3125-A490 unless pre-baked and certified).
- **HDG restriction**: hot-dip galvanising of bolts with $R_m > 1000$ MPa
  is not permitted unless a specific pre- and post-bake HE relief procedure
  per ASTM A153 / DIN EN ISO 10684 is applied.

---

## 9. Standards Reference Summary

| Standard | Scope |
|---|---|
| **ISO 724:1993** | Metric thread geometry |
| **ISO 898-1:2013** | Bolt and screw mechanical properties, classes 4.6–12.9 |
| **ISO 898-2:2012** | Nut mechanical properties, classes 4–12 |
| **ISO 3506-1:2020** | Stainless steel bolt/screw properties (A2, A4, C1) |
| **ISO 9223:2012** | Corrosion of metals — atmospheric classification |
| **ISO 12944:2018** | Protective paint systems for steel |
| **ISO 4042:2018** | Electroplated coatings, HE risk guidelines |
| **ISO 10684:2004** | Hot-dip galvanised fasteners |
| **VDI 2230-1:2015** | Systematic calculation of highly stressed bolted joints |
| **ASTM A307-14** | Low-carbon steel bolt grades A and B |
| **ASTM A325-14** | High-strength bolts, types 1 and 3 |
| **ASTM A354-11** | Alloy steel bolt grades BC and BD |
| **ASTM A490-14** | High-strength alloy steel bolts |
| **ASTM F3125-21** | Structural bolt assemblies |
| **ASTM A563-15** | Carbon and alloy steel nuts |
| **ASTM A194-19** | Carbon and alloy steel nuts for high-pressure service |
| **SAE J429:2014** | Mechanical and material requirements — bolts, grades 1–8 |
| **SAE J995:2011** | Mechanical and material requirements — nuts, grades 2–8 |
| **AISC 360-22** | Specification for structural steel buildings (bolt capacities §J) |
| **EN 1993-1-8:2005** | Design of steel structures — joints |
| **EN 1993-1-2:2005** | Design of steel structures — fire resistance / elevated T |
| **ASME B1.1:2019** | Unified inch screw threads (UNC / UNF) |
