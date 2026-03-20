"""
Core selection engine.

Orchestrates the full fastener selection process:


  1. Build candidate pool from standard registry + candidate diameters.
  2. Apply hard constraint filters (corrosion, temperature, HE, load type).
  3. Compute capacities and utilisation ratios for each remaining candidate.
  4. Apply load capacity filters (reject under-capacity candidates).
  5. Score and rank the qualified candidates.
  6. Return the SelectionResult.

References
----------
- VDI 2230:2014   Systematic calculation of highly stressed bolted joints
- ISO 898-1:2013  Mechanical properties of fasteners
- AISC 360-22     Specification for Structural Steel Buildings
- Shigley's Mechanical Engineering Design, 10th ed.
"""

from __future__ import annotations

from fastener_selector.calculations.fatigue import (
    estimate_bolt_endurance_limit_MPa,
    goodman,
)
from fastener_selector.calculations.joint import (
    bolt_stiffness_N_mm,
    joint_separation_load_N,
    joint_stiffness_N_mm,
    load_introduction_factor,
)
from fastener_selector.calculations.preload import (
    preload_range,
    tightening_torque_Nmm,
)
from fastener_selector.calculations.strength import (
    combined_utilization_ratio,
    shear_capacity_bolt,
    shear_capacity_slip_critical,
    tensile_capacity,
)
from fastener_selector.calculations.threads import iso_thread_geometry
from fastener_selector.core.constants import (
    E_ALUMINIUM_MPA,
    E_STAINLESS_MPA,
    E_STEEL_MPA,
)
from fastener_selector.db.repository import list_iso_coarse_diameters
from fastener_selector.core.models import (
    ApplicationRequirements,
    CoatingType,
    Environment,
    FastenerCandidate,
    FastenerType,
    JointGeometry,
    LoadCase,
    LoadType,
    SelectionRequest,
    SelectionResult,
    ThreadSeries,
)
from fastener_selector.materials.corrosion import (
    CorrosionRating,
    evaluate_corrosion_suitability,
)
from fastener_selector.materials.temperature import (
    check_low_temperature_suitability,
    temperature_tensile_factor,
    temperature_yield_factor,
)
from fastener_selector.selection.filters import (
    CandidateSpec,
    apply_all_filters,
)
from fastener_selector.standards.registry import StandardRegistry

# ---------------------------------------------------------------------------
# Grade-to-material key mapping
# ---------------------------------------------------------------------------

_GRADE_TO_MATERIAL: dict[str, str] = {
    "4.6":        "carbon_steel_low",
    "4.8":        "carbon_steel_low",
    "5.6":        "carbon_steel_medium",
    "5.8":        "carbon_steel_medium",
    "6.8":        "carbon_steel_medium",
    "8.8":        "carbon_steel_medium",
    "9.8":        "carbon_steel_medium",
    "10.9":       "alloy_steel_4140",
    "12.9":       "alloy_steel_4140",
    "A2-50":      "ss_304",
    "A2-70":      "ss_304",
    "A2-80":      "ss_304",
    "A4-50":      "ss_316",
    "A4-70":      "ss_316",
    "A4-80":      "ss_316",
    "C1-50":      "ss_410",
    "C1-110":     "ss_410",
    "A307-A":     "carbon_steel_low",
    "A307-B":     "carbon_steel_low",
    "A325-T1":    "carbon_steel_medium",
    "A325-T3":    "carbon_steel_medium",
    "A354-BC":    "alloy_steel_4140",
    "A354-BD":    "alloy_steel_4140",
    "A490-T1":    "alloy_steel_4140",
    "F3125-A325": "carbon_steel_medium",
    "F3125-A490": "alloy_steel_4140",
    "G1":         "carbon_steel_low",
    "G2":         "carbon_steel_low",
    "G5":         "carbon_steel_medium",
    "G7":         "alloy_steel_4340",
    "G8":         "alloy_steel_4140",
}

# Young's modulus mapping by material key
_MATERIAL_MODULUS: dict[str, float] = {
    "carbon_steel_low":    E_STEEL_MPA,
    "carbon_steel_medium": E_STEEL_MPA,
    "alloy_steel_4140":    E_STEEL_MPA,
    "alloy_steel_4340":    E_STEEL_MPA,
    "ss_304":              E_STAINLESS_MPA,
    "ss_316":              E_STAINLESS_MPA,
    "ss_316L":             E_STAINLESS_MPA,
    "ss_410":              E_STAINLESS_MPA,
    "aluminium_6061_T6":   E_ALUMINIUM_MPA,
    "aluminium_2024_T4":   E_ALUMINIUM_MPA,
    "titanium_grade5":     114_000.0,
    "inconel_718":         200_000.0,
}

# Nominal diameters to evaluate [mm]
_METRIC_DIAMETERS: list[float] = [
    4.0, 5.0, 6.0, 8.0, 10.0, 12.0, 14.0, 16.0, 18.0, 20.0,
    22.0, 24.0, 27.0, 30.0, 33.0, 36.0, 39.0, 42.0, 48.0,
]


# ---------------------------------------------------------------------------
# Clamped material Young's modulus lookup
# ---------------------------------------------------------------------------

def _clamped_modulus(clamped_material: str) -> float:
    """Return Young's modulus for the clamped material."""
    mapping = {
        "steel":       E_STEEL_MPA,
        "aluminium":   E_ALUMINIUM_MPA,
        "aluminum":    E_ALUMINIUM_MPA,
        "cast_iron":   100_000.0,
        "composite":   50_000.0,
        "wood":        12_000.0,
        "plastic":     3_000.0,
    }
    return mapping.get(clamped_material.lower(), E_STEEL_MPA)


# ---------------------------------------------------------------------------
# Selection engine
# ---------------------------------------------------------------------------

class SelectionEngine:
    """
    Main fastener selection engine.

    Usage
    -----
        engine = SelectionEngine()
        result = engine.select(request)
    """

    def __init__(self) -> None:
        self._registry = StandardRegistry()

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def select(self, request: SelectionRequest) -> SelectionResult:
        """
        Execute the full selection process for the given request.

        Parameters
        ----------
        request : SelectionRequest aggregating load, environment, joint, and
                  application requirements.

        Returns
        -------
        SelectionResult with ranked candidates and engineering summary.
        """
        load = request.load
        env = request.environment
        joint = request.joint
        reqs = request.requirements

        notes: list[str] = []

        # 1. Build candidate pool
        raw_candidates = self._build_candidate_pool(reqs)
        total_evaluated = len(raw_candidates)
        notes.append(f"Candidate pool: {total_evaluated} combinations evaluated.")

        # 2. Apply hard constraint filters
        filtered, rejection_log = apply_all_filters(raw_candidates, reqs, env, load)
        notes.append(
            f"After hard constraints: {len(filtered)} candidates remain "
            f"({total_evaluated - len(filtered)} eliminated)."
        )

        # 3. Full capacity analysis
        per_bolt_tensile = load.axial_force_N / joint.num_fasteners
        per_bolt_shear   = load.shear_force_N / joint.num_fasteners
        sf = load.safety_factor

        qualified: list[FastenerCandidate] = []
        disqualified: list[FastenerCandidate] = []

        for spec in filtered:
            candidate = self._analyse_candidate(
                spec=spec,
                per_bolt_tensile_N=per_bolt_tensile,
                per_bolt_shear_N=per_bolt_shear,
                safety_factor=sf,
                joint=joint,
                load=load,
                env=env,
                reqs=reqs,
            )
            # Attach any pre-filter rejection messages
            extra_reasons = rejection_log.get(spec.designation, [])
            candidate.disqualification_reasons.extend(extra_reasons)

            if candidate.is_qualified:
                qualified.append(candidate)
            else:
                disqualified.append(candidate)

        # 4. Rank qualified candidates
        qualified.sort(key=lambda c: (c.utilization_ratio, c.cost_index))

        # 5. Determine governing failure mode
        governing = self._governing_failure_mode(qualified)

        notes.append(
            f"Qualified candidates: {len(qualified)} | "
            f"Disqualified: {len(disqualified)}."
        )

        return SelectionResult(
            request=request,
            candidates=qualified + disqualified,
            total_candidates_evaluated=total_evaluated,
            total_qualified=len(qualified),
            governing_failure_mode=governing,
            notes=notes,
        )

    # ------------------------------------------------------------------
    # Candidate pool construction
    # ------------------------------------------------------------------

    def _build_candidate_pool(
        self, reqs: ApplicationRequirements
    ) -> list[CandidateSpec]:
        """Build the initial flat list of (grade, diameter) candidates."""
        pool: list[CandidateSpec] = []
        bolt_grades = self._registry.all_bolt_grades()

        for grade in bolt_grades:
            # Filter by preferred standard (early exit)
            if (
                reqs.preferred_standard
                and grade.standard_family.upper() != reqs.preferred_standard.upper()
            ):
                continue

            # For metric thread series, iterate over standard diameters
            if reqs.thread_series in (
                ThreadSeries.ISO_METRIC_COARSE,
                ThreadSeries.ISO_METRIC_FINE,
            ):
                for d in _METRIC_DIAMETERS:
                    if reqs.diameter_min_mm and d < reqs.diameter_min_mm:
                        continue
                    if reqs.diameter_max_mm and d > reqs.diameter_max_mm:
                        continue
                    # ASTM bolts use inch sizing; map approximately
                    if grade.standard_family in ("ASTM", "SAE"):
                        continue   # Handle separately below

                    material_key = _GRADE_TO_MATERIAL.get(grade.raw_grade_id, "carbon_steel_medium")
                    pool.append(CandidateSpec(
                        standard_family=grade.standard_family,
                        grade_id=grade.raw_grade_id,
                        nominal_diameter_mm=d,
                        material_key=material_key,
                        tensile_strength_MPa=grade.tensile_strength_min_MPa,
                        proof_load_MPa=grade.proof_load_MPa,
                        yield_strength_MPa=grade.yield_strength_min_MPa,
                        cost_index=grade.cost_index,
                        hydrogen_embrittlement_risk=grade.hydrogen_embrittlement_risk,
                        hardness_max_HRC=grade.hardness_max_HRC,
                        material_description=grade.material_description,
                        designation=f"M{int(d)}-{grade.raw_grade_id}",
                    ))

            # ASTM / SAE inch diameters mapped to mm
            if grade.standard_family in ("ASTM", "SAE"):
                inch_sizes_mm = [
                    (0.25, 6.35),
                    (0.375, 9.525),
                    (0.50, 12.7),
                    (0.625, 15.875),
                    (0.75, 19.05),
                    (0.875, 22.225),
                    (1.0, 25.4),
                    (1.125, 28.575),
                    (1.25, 31.75),
                    (1.375, 34.925),
                    (1.5, 38.1),
                ]
                for d_in, d_mm in inch_sizes_mm:
                    if reqs.diameter_min_mm and d_mm < reqs.diameter_min_mm:
                        continue
                    if reqs.diameter_max_mm and d_mm > reqs.diameter_max_mm:
                        continue
                    material_key = _GRADE_TO_MATERIAL.get(grade.raw_grade_id, "carbon_steel_medium")
                    pool.append(CandidateSpec(
                        standard_family=grade.standard_family,
                        grade_id=grade.raw_grade_id,
                        nominal_diameter_mm=d_mm,
                        material_key=material_key,
                        tensile_strength_MPa=grade.tensile_strength_min_MPa,
                        proof_load_MPa=grade.proof_load_MPa,
                        yield_strength_MPa=grade.yield_strength_min_MPa,
                        cost_index=grade.cost_index,
                        hydrogen_embrittlement_risk=grade.hydrogen_embrittlement_risk,
                        hardness_max_HRC=grade.hardness_max_HRC,
                        material_description=grade.material_description,
                        designation=f'{d_in}"Ø-{grade.raw_grade_id}',
                    ))

        return pool

    # ------------------------------------------------------------------
    # Full capacity analysis for a single candidate
    # ------------------------------------------------------------------

    def _analyse_candidate(
        self,
        spec: CandidateSpec,
        per_bolt_tensile_N: float,
        per_bolt_shear_N: float,
        safety_factor: float,
        joint: JointGeometry,
        load: LoadCase,
        env: Environment,
        reqs: ApplicationRequirements,
    ) -> FastenerCandidate:
        """Compute all capacity and utilisation values for one candidate."""
        d = spec.nominal_diameter_mm
        warnings: list[str] = []
        disq_reasons: list[str] = []

        # --- Thread geometry ---
        try:
            thread = iso_thread_geometry(d)
        except Exception:
            # Try nearest available diameter
            available = sorted(list_iso_coarse_diameters())
            nearest_d = min(available, key=lambda x: abs(x - d))
            thread = iso_thread_geometry(nearest_d)
            d = nearest_d

        # --- Temperature effects on material properties ---
        material_key = spec.material_key
        max_T = env.temperature_max_C
        ky = temperature_yield_factor(material_key, max_T)
        ku = temperature_tensile_factor(material_key, max_T)
        effective_yield = spec.yield_strength_MPa * ky
        effective_tensile = spec.tensile_strength_MPa * ku
        effective_proof = spec.proof_load_MPa * ky  # Approximate
        # For grades without a specified proof load (e.g. ASTM A307), substitute
        # 85 % of effective yield as a conservative proxy.
        if effective_proof <= 0.0:
            effective_proof = 0.85 * effective_yield
            warnings.append(
                "No proof load specified for this grade; "
                "0.85 * Fy used as a conservative proxy for preload calculations."
            )

        if ky < 0.95:
            warnings.append(
                f"Temperature {max_T} degC reduces yield strength by "
                f"{(1-ky)*100:.1f}% to {effective_yield:.0f} MPa."
            )

        # --- Preload calculation ---
        coating = reqs.coating or CoatingType.NONE
        from fastener_selector.core.constants import (
            FRICTION_COEFFICIENT_HEAD_DRY,
            FRICTION_COEFFICIENT_THREAD_DRY,
        )

        if coating in (CoatingType.HOT_DIP_GALVANIZED, CoatingType.MECHANICAL_GALVANIZED):
            mu_t = 0.18
            mu_h = 0.18
        elif coating == CoatingType.PTFE_COATED:
            mu_t = 0.05
            mu_h = 0.05
        elif coating == CoatingType.DACROMET:
            mu_t = 0.09
            mu_h = 0.09
        elif coating == CoatingType.ELECTROPLATED_ZINC:
            mu_t = 0.12
            mu_h = 0.12
        else:
            mu_t = FRICTION_COEFFICIENT_THREAD_DRY
            mu_h = FRICTION_COEFFICIENT_HEAD_DRY

        F_V_min, F_V_max = preload_range(
            proof_load_stress_MPa=effective_proof,
            stress_area_mm2=thread.stress_area_mm2,
            tightening_utilisation=0.90,
            tightening_method="torque_wrench_manual",
        )
        preload_N = F_V_min  # Use minimum (conservative for clamping check)

        M_A = tightening_torque_Nmm(
            preload_N=F_V_max,
            pitch_mm=thread.pitch_mm,
            pitch_diameter_mm=thread.pitch_diameter_mm,
            minor_diameter_mm=thread.minor_diameter_mm,
            nominal_diameter_mm=d,
            friction_coefficient_thread=mu_t,
            friction_coefficient_head=mu_h,
        )

        # --- Tensile capacity ---
        F_t_cap = tensile_capacity(
            thread.stress_area_mm2, effective_proof, safety_factor
        )

        # --- Shear capacity ---
        if joint.joint_type.value == "friction":
            F_v_cap = shear_capacity_slip_critical(
                preload_N=preload_N,
                num_slip_planes=1,
                slip_coefficient=joint.slip_coefficient,
                safety_factor=safety_factor,
            )
        else:
            F_v_cap = shear_capacity_bolt(
                stress_area_mm2=thread.stress_area_mm2,
                tensile_strength_MPa=effective_tensile,
                safety_factor=safety_factor,
                shear_plane_in_thread=True,
            )

        # --- Utilisation ratios ---
        t_util = per_bolt_tensile_N / F_t_cap if F_t_cap > 0 else float("inf")
        v_util = per_bolt_shear_N / F_v_cap if F_v_cap > 0 else float("inf")
        if F_t_cap > 0 and F_v_cap > 0:
            combined_util = combined_utilization_ratio(
                per_bolt_tensile_N, per_bolt_shear_N, F_t_cap, F_v_cap
            )
        else:
            combined_util = max(t_util, v_util)

        # --- Fatigue utilisation (dynamic loads) ---
        fat_util = 0.0
        if load.load_type in (LoadType.DYNAMIC, LoadType.CYCLIC_FULLY_REVERSED):
            E_bolt = _MATERIAL_MODULUS.get(material_key, E_STEEL_MPA)
            E_joint = _clamped_modulus(joint.clamped_material)
            try:
                k_bolt = bolt_stiffness_N_mm(d, thread.stress_area_mm2, joint.grip_length_mm, E_bolt)
                k_joint = joint_stiffness_N_mm(d, joint.grip_length_mm, E_joint)
                phi = load_introduction_factor(k_bolt, k_joint)
                # Cyclic force amplitude on bolt
                F_a = per_bolt_tensile_N * 0.5  # approximate amplitude = F/2
                F_bolt_amp = phi * F_a
                sigma_a = F_bolt_amp / thread.stress_area_mm2
                sigma_m  = preload_N / thread.stress_area_mm2
                Se = estimate_bolt_endurance_limit_MPa(
                    effective_tensile, spec.grade_id, thread_rolled=True
                )
                fat = goodman(sigma_a, sigma_m, Se, effective_tensile, safety_factor)
                fat_util = fat.utilization_ratio
                if fat.utilization_ratio > 1.0:
                    disq_reasons.append(
                        f"Fatigue assessment FAILS (Goodman UC={fat.utilization_ratio:.2f}). "
                        f"sigma_a={sigma_a:.1f} MPa, sigma_m={sigma_m:.1f} MPa, Se={Se:.1f} MPa."
                    )
            except Exception as exc:
                warnings.append(f"Fatigue calculation skipped: {exc}")

        # --- Joint separation check ---
        try:
            E_joint_c = _clamped_modulus(joint.clamped_material)
            k_bolt_sep = bolt_stiffness_N_mm(d, thread.stress_area_mm2, joint.grip_length_mm)
            k_joint_sep = joint_stiffness_N_mm(d, joint.grip_length_mm, E_joint_c)
            phi_sep = load_introduction_factor(k_bolt_sep, k_joint_sep)
            F_sep = joint_separation_load_N(preload_N, phi_sep)
            if per_bolt_tensile_N > F_sep:
                warnings.append(
                    f"Joint separation risk: applied load {per_bolt_tensile_N:.0f} N "
                    f"exceeds separation load {F_sep:.0f} N. Increase preload or reduce load."
                )
        except Exception:
            pass

        # --- Disqualification ---
        governing_util = max(t_util, v_util, combined_util, fat_util)
        if t_util > 1.0:
            disq_reasons.append(
                f"Tensile capacity insufficient: UC_t={t_util:.2f} > 1.0 "
                f"(capacity={F_t_cap:.0f} N, demand={per_bolt_tensile_N:.0f} N)."
            )
        if v_util > 1.0:
            disq_reasons.append(
                f"Shear capacity insufficient: UC_v={v_util:.2f} > 1.0 "
                f"(capacity={F_v_cap:.0f} N, demand={per_bolt_shear_N:.0f} N)."
            )
        if combined_util > 1.0 and not disq_reasons:
            disq_reasons.append(
                f"Combined tensile+shear interaction check fails: UC={combined_util:.2f} > 1.0."
            )

        # --- Corrosion evaluation (for notes, not filtering here) ---
        corr_eval = evaluate_corrosion_suitability(
            material_key=material_key,
            coating=reqs.coating or CoatingType.NONE,
            corrosion_category=env.corrosion_category,
            fluid_contact=env.fluid_contact,
            hydrogen_embrittlement_risk=env.hydrogen_embrittlement_risk,
            tensile_strength_MPa=effective_tensile,
            outdoor_exposure=env.outdoor_exposure,
        )
        warnings.extend(corr_eval.warnings)
        corr_suitable = corr_eval.rating != CorrosionRating.NOT_SUITABLE
        corr_notes = " | ".join(corr_eval.notes) if corr_eval.notes else ""

        # --- Low temperature note ---
        lt_ok, lt_msg = check_low_temperature_suitability(material_key, env.temperature_min_C)
        if not lt_ok:
            disq_reasons.append(lt_msg)
        elif "DBTT" in lt_msg or "near" in lt_msg.lower():
            warnings.append(lt_msg)

        # --- Length estimation ---
        from fastener_selector.calculations.strength import minimum_bolt_length_mm
        length = minimum_bolt_length_mm(joint.grip_length_mm, d)

        # --- Designation string ---
        designation = f"M{d:.0f} x {thread.pitch_mm:.2f} x {length:.0f} - {spec.grade_id}"

        return FastenerCandidate(
            designation=designation,
            fastener_type=FastenerType.HEX_BOLT,
            standard=spec.standard_family,
            grade=spec.grade_id,
            material_description=spec.material_description,
            coating=reqs.coating or CoatingType.NONE,
            thread=thread,
            nominal_diameter_mm=d,
            length_mm=length,
            proof_load_stress_MPa=effective_proof,
            yield_strength_MPa=effective_yield,
            tensile_strength_MPa=effective_tensile,
            hardness_HRC_max=spec.hardness_max_HRC if spec.hardness_max_HRC > 0 else None,
            tensile_capacity_N=F_t_cap,
            shear_capacity_N=F_v_cap,
            preload_N=preload_N,
            tightening_torque_Nmm=M_A,
            utilization_ratio=governing_util,
            tensile_utilization=t_util,
            shear_utilization=v_util,
            combined_utilization=combined_util,
            fatigue_utilization=fat_util,
            corrosion_suitable=corr_suitable,
            corrosion_notes=corr_notes,
            warnings=warnings,
            disqualification_reasons=disq_reasons,
            is_qualified=len(disq_reasons) == 0,
            cost_index=spec.cost_index,
        )

    # ------------------------------------------------------------------
    # Governing failure mode identification
    # ------------------------------------------------------------------

    @staticmethod
    def _governing_failure_mode(candidates: list[FastenerCandidate]) -> str:
        if not candidates:
            return "N/A"
        max_t = max(c.tensile_utilization for c in candidates)
        max_v = max(c.shear_utilization for c in candidates)
        max_c = max(c.combined_utilization for c in candidates)
        max_f = max(c.fatigue_utilization for c in candidates)
        vals = {
            "Tensile":          max_t,
            "Shear":            max_v,
            "Combined (T+V)":   max_c,
            "Fatigue (Goodman)":max_f,
        }
        return max(vals, key=lambda k: vals[k])
