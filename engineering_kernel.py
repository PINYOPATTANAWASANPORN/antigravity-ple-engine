# Copyright 2026 Antigravity Core Kernel & Contributors
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Antigravity Deterministic Physical-Engineering Kernel (v3.0-Champion).

Pure-Python (zero external dependency) engineering calculation and verification
solvers spanning Structural, Geotechnical, Civil/Water, Electrical MV/LV,
Mechanical/HVAC/Process, Plumbing/Fire, Healthcare/Semiconductor Cleanroom,
School/Life-Safety, Construction Economics/LCCA, Acoustics, Solar/BESS,
Structural Dynamics, and Zero-Trust Physics/Conservation/Guardband Auditing.
"""

from __future__ import annotations

import math
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple


class OptimizationGuardband:
    """Domain-specific safety guardbands separating Sizing vs Verification modes.

    CRITICAL RULE:
    - mode == "verification" (auditing an existing design for Pass/Fail):
      epsilon = 0.0 (uses exact code limit so compliant designs at DCR=0.994 PASS).
    - mode == "sizing" (selecting/downsizing new catalog members for O' score):
      applies conservative domain guardband (Limit * (1 - rel_eps) or Limit - abs_eps)
      so minor impedance/rounding table differences never flip G from 1 -> 0.
    """

    REL_MARGINS: Dict[str, float] = {
        "strength_dcr": 0.015,       # Target DCR <= 0.985 when sizing
        "thermal_ampacity": 0.025,   # Target I_demand / I_derated <= 0.975
        "geometry_clearance": 0.010, # 1.0% extra clearance margin
        "drift_deflection": 0.015,   # Target drift/deflection <= 0.985 * allowable
        "pulling_swbp": 0.020,       # 2.0% margin on cable tension & SWBP
    }
    ABS_PCT_MARGINS: Dict[str, float] = {
        "voltage_drop_pct": 0.08,    # Target <= 2.92% (for 3%) and <= 4.92% (for 5%)
    }

    @classmethod
    def effective_limit(
        cls,
        raw_limit: float,
        domain: str = "strength_dcr",
        mode: str = "verification",
    ) -> float:
        """Returns the effective upper limit for `mode` ('verification' or 'sizing')."""
        if mode.lower() != "sizing":
            return raw_limit
        if domain in cls.ABS_PCT_MARGINS:
            return max(0.0, raw_limit - cls.ABS_PCT_MARGINS[domain])
        rel = cls.REL_MARGINS.get(domain, 0.015)
        return raw_limit * (1.0 - rel)

    @classmethod
    def select_minimum_cost_option(
        cls,
        candidates: Sequence[Dict[str, Any]],
        demand_key: str,
        capacity_key: str,
        cost_key: str,
        domain: str = "strength_dcr",
    ) -> Optional[Dict[str, Any]]:
        """Selects cheapest catalog option preferring guardbanded DCR <= 1 - eps,
        falling back to exact DCR <= 1.0 only if no guardbanded option exists.
        """
        safe_limit = cls.effective_limit(1.0, domain=domain, mode="sizing")
        guarded: List[Dict[str, Any]] = []
        exact_feasible: List[Dict[str, Any]] = []
        for item in candidates:
            cap = float(item[capacity_key])
            dem = float(item[demand_key])
            if cap <= 0:
                continue
            dcr = dem / cap
            enriched = {**item, "computed_dcr": round(dcr, 5)}
            if dcr <= safe_limit + 1e-12:
                guarded.append(enriched)
            elif dcr <= 1.0 + 1e-12:
                exact_feasible.append(enriched)
        pool = guarded if guarded else exact_feasible
        if not pool:
            return None
        return min(pool, key=lambda x: (float(x[cost_key]), x["computed_dcr"]))


class SuperStructuralKernel:
    """Advanced Structural Engineering per ACI 318-19, AISC 360-16, AISC 341-16, ASCE 7-16, SDI."""

    @staticmethod
    def aci_punching_shear(
        vu_kips: float,
        fc_psi: float,
        d_in: float,
        col_c1_in: float,
        col_c2_in: float,
        col_location: str = "interior",
        beta_c: Optional[float] = None,
        lambda_factor: float = 1.0,
    ) -> Dict[str, Any]:
        """ACI 318-19 Section 22.6.5.2 two-way punching shear check around columns."""
        if d_in <= 0 or fc_psi <= 0 or min(col_c1_in, col_c2_in) <= 0:
            raise ValueError("Effective depth, fc_psi, and column dimensions must be positive")
        if beta_c is None:
            beta_c = max(col_c1_in, col_c2_in) / min(col_c1_in, col_c2_in)

        loc = col_location.lower().strip()
        if loc == "interior":
            alpha_s = 40.0
            b0_in = 2.0 * (col_c1_in + d_in) + 2.0 * (col_c2_in + d_in)
        elif loc == "edge":
            alpha_s = 30.0
            b0_in = 2.0 * (col_c1_in + d_in / 2.0) + (col_c2_in + d_in)
        else:
            alpha_s = 20.0
            b0_in = (col_c1_in + d_in / 2.0) + (col_c2_in + d_in / 2.0)

        # ACI 318-19 22.6.5.2 size effect factor (US Customary: d in inches -> 1 + d/10)
        lambda_s = min(1.0, math.sqrt(2.0 / (1.0 + d_in / 10.0)))
        sqrt_fc = math.sqrt(fc_psi)
        vc1 = (2.0 + 4.0 / beta_c) * lambda_s * lambda_factor * sqrt_fc * b0_in * d_in
        vc2 = (alpha_s * d_in / b0_in + 2.0) * lambda_s * lambda_factor * sqrt_fc * b0_in * d_in
        vc3 = 4.0 * lambda_s * lambda_factor * sqrt_fc * b0_in * d_in

        vc_nom_lbs = min(vc1, vc2, vc3)
        phi = 0.75
        phi_vc_kips = (phi * vc_nom_lbs) / 1000.0
        dcr = vu_kips / phi_vc_kips if phi_vc_kips > 0 else float("inf")

        return {
            "critical_perimeter_b0_in": round(b0_in, 2),
            "size_effect_lambda_s": round(lambda_s, 4),
            "phi_vc_kips": round(phi_vc_kips, 2),
            "demand_vu_kips": round(vu_kips, 2),
            "dcr": round(dcr, 3),
            "is_adequate": dcr <= 1.0,
        }

    @staticmethod
    def rc_flexural_design(
        mu_kip_ft: float,
        fc_psi: float,
        fy_psi: float,
        b_in: float,
        d_in: float,
    ) -> Dict[str, Any]:
        """ACI 318-19 singly reinforced rectangular beam flexural design."""
        if fc_psi <= 0 or fy_psi <= 0 or b_in <= 0 or d_in <= 0:
            raise ValueError("Beam section and material properties must be positive")
        phi = 0.90
        mu_lb_in = mu_kip_ft * 12_000.0
        rn = mu_lb_in / (phi * b_in * (d_in ** 2))

        term = 1.0 - (2.0 * rn) / (0.85 * fc_psi)
        if term <= 0:
            raise ValueError("Section over-reinforced; compression steel or deeper section required")

        rho_req = (0.85 * fc_psi / fy_psi) * (1.0 - math.sqrt(term))
        rho_min1 = (3.0 * math.sqrt(fc_psi)) / fy_psi
        rho_min2 = 200.0 / fy_psi
        rho_min = max(rho_min1, rho_min2)
        rho_design = max(rho_req, rho_min)

        as_req_in2 = rho_design * b_in * d_in
        a_in = (as_req_in2 * fy_psi) / (0.85 * fc_psi * b_in)
        beta1 = 0.85 if fc_psi <= 4000.0 else max(0.65, 0.85 - 0.05 * ((fc_psi - 4000.0) / 1000.0))
        c_in = a_in / beta1
        eps_t = 0.003 * (d_in - c_in) / c_in if c_in > 0 else float("inf")
        eps_ty = fy_psi / 29_000_000.0
        is_tension_controlled = eps_t >= (eps_ty + 0.003)
        phi_eff = 0.90 if is_tension_controlled else max(0.65, 0.65 + 0.25 * (eps_t - eps_ty) / 0.003)
        phi_mn_kip_ft = (phi_eff * as_req_in2 * fy_psi * (d_in - a_in / 2.0)) / 12_000.0

        return {
            "as_design_in2": round(as_req_in2, 3),
            "rho_design": round(rho_design, 5),
            "rho_min": round(rho_min, 5),
            "whitney_depth_a_in": round(a_in, 3),
            "net_tensile_strain_eps_t": round(eps_t, 5),
            "tension_controlled": is_tension_controlled,
            "phi_mn_kip_ft": round(phi_mn_kip_ft, 2),
        }

    @staticmethod
    def steel_beam_ltb(
        mp_kip_ft: float,
        fy_ksi: float,
        sx_in3: float,
        lb_ft: float,
        lp_ft: float,
        lr_ft: float,
        cb: float = 1.0,
        rts_in: Optional[float] = None,
        j_in4: float = 0.0,
        h0_in: float = 0.0,
    ) -> Dict[str, Any]:
        """AISC 360-16 Chapter F2 flexural capacity with Lateral-Torsional Buckling (LTB)."""
        phi = 0.90
        mr_kip_ft = (0.7 * fy_ksi * sx_in3) / 12.0

        if lb_ft <= lp_ft:
            mn = mp_kip_ft
            regime = "Plastic Yielding (Zone 1)"
        elif lb_ft <= lr_ft:
            if lr_ft <= lp_ft:
                raise ValueError("lr_ft must exceed lp_ft")
            mn = cb * (mp_kip_ft - (mp_kip_ft - mr_kip_ft) * ((lb_ft - lp_ft) / (lr_ft - lp_ft)))
            mn = min(mn, mp_kip_ft)
            regime = "Inelastic LTB"
        else:
            if rts_in and rts_in > 0 and h0_in > 0:
                e_ksi = 29_000.0
                slend = (lb_ft * 12.0) / rts_in
                fcr_ksi = (cb * (math.pi ** 2) * e_ksi / (slend ** 2)) * math.sqrt(
                    1.0 + 0.078 * (j_in4 / (sx_in3 * h0_in)) * (slend ** 2)
                )
                mn = min((fcr_ksi * sx_in3) / 12.0, mp_kip_ft)
            else:
                factor = (lr_ft / lb_ft) ** 2
                mn = min(cb * mr_kip_ft * factor, mp_kip_ft)
            regime = "Elastic LTB"

        phi_mn = phi * mn
        return {
            "unbraced_length_lb_ft": lb_ft,
            "regime": regime,
            "nominal_mn_kip_ft": round(mn, 2),
            "phi_mn_kip_ft": round(phi_mn, 2),
        }

    @staticmethod
    def seismic_elf_base_shear(
        sds: float,
        sd1: float,
        r_factor: float,
        importance_ie: float,
        t_fundamental_sec: float,
        t_long_tl_sec: float,
        w_seismic_weight_kips: float,
        s1_g: float = 0.0,
    ) -> Dict[str, Any]:
        """ASCE 7-16 Section 12.8 Equivalent Lateral Force (ELF) Seismic Base Shear V = Cs * W."""
        if r_factor <= 0 or importance_ie <= 0 or t_fundamental_sec <= 0:
            raise ValueError("R, Ie, and period T must be positive")
        cs_calc = sds / (r_factor / importance_ie)

        if t_fundamental_sec <= t_long_tl_sec:
            cs_max = sd1 / (t_fundamental_sec * (r_factor / importance_ie))
        else:
            cs_max = (sd1 * t_long_tl_sec) / ((t_fundamental_sec ** 2) * (r_factor / importance_ie))

        cs_min1 = max(0.044 * sds * importance_ie, 0.01)
        cs_min_s1 = (0.5 * s1_g) / (r_factor / importance_ie) if s1_g >= 0.6 else 0.0
        cs_min = max(cs_min1, cs_min_s1)

        cs_governing = max(min(cs_calc, cs_max), cs_min)
        v_base_shear_kips = cs_governing * w_seismic_weight_kips
        return {
            "cs_coefficient": round(cs_governing, 4),
            "base_shear_kips": round(v_base_shear_kips, 2),
            "cs_max": round(cs_max, 4),
            "cs_min": round(cs_min, 4),
        }

    @staticmethod
    def aisc_bolt_shear_bearing(
        vu_kips: float,
        bolt_dia_in: float,
        num_bolts: int,
        plate_thickness_in: float,
        fu_ksi: float,
        fnv_ksi: Optional[float] = None,
        clear_distance_lc_in: float = 1.5,
        num_shear_planes: int = 1,
        threads_included: bool = True,
        bolt_group: str = "A",
        deformation_considered: bool = True,
    ) -> Dict[str, Any]:
        """AISC 360-16 Section J3.6 & J3.10: Exact Table J3.2 Bolt Shear & Bearing/Tearout.

        Table J3.2 values (already account for thread condition N vs X):
        - Group A (A325 / F3125 Gr A325): N = 54 ksi, X = 68 ksi
        - Group B (A490 / F3125 Gr A490): N = 68 ksi, X = 84 ksi
        - A307: 27 ksi
        """
        if bolt_dia_in <= 0 or num_bolts <= 0 or plate_thickness_in <= 0 or fu_ksi <= 0:
            raise ValueError("Bolt geometry, count, plate thickness, and Fu must be positive")
        phi = 0.75
        ab = (math.pi / 4.0) * (bolt_dia_in ** 2)

        if fnv_ksi is not None:
            fnv_eff = fnv_ksi
        else:
            grp = bolt_group.upper().strip()
            if grp in ("A", "A325"):
                fnv_eff = 54.0 if threads_included else 68.0
            elif grp in ("B", "A490"):
                fnv_eff = 68.0 if threads_included else 84.0
            elif grp == "A307":
                fnv_eff = 27.0
            else:
                raise ValueError(f"Unknown bolt_group: {bolt_group}")

        rn_shear = fnv_eff * ab * num_shear_planes * num_bolts
        phi_rn_shear = phi * rn_shear

        c_bear, c_tear = (2.4, 1.2) if deformation_considered else (3.0, 1.5)
        rn_bearing = c_bear * bolt_dia_in * plate_thickness_in * fu_ksi * num_bolts
        rn_tearout = c_tear * clear_distance_lc_in * plate_thickness_in * fu_ksi * num_bolts
        rn_bearing_tearout = min(rn_bearing, rn_tearout)
        phi_rn_bearing = phi * rn_bearing_tearout

        phi_rn_governing = min(phi_rn_shear, phi_rn_bearing)
        dcr = vu_kips / phi_rn_governing if phi_rn_governing > 0 else float("inf")
        governing_limit_state = "Bolt Shear Rupture" if phi_rn_shear <= phi_rn_bearing else "Bearing/Tearout"

        return {
            "fnv_used_ksi": round(fnv_eff, 2),
            "phi_rn_shear_kips": round(phi_rn_shear, 2),
            "phi_rn_bearing_tearout_kips": round(phi_rn_bearing, 2),
            "phi_rn_governing_kips": round(phi_rn_governing, 2),
            "demand_vu_kips": round(vu_kips, 2),
            "dcr": round(dcr, 3),
            "governing_limit_state": governing_limit_state,
            "is_adequate": dcr <= 1.0,
        }

    @staticmethod
    def aisc_block_shear(
        ru_kips: float,
        agv_in2: float,
        anv_in2: float,
        ant_in2: float,
        fy_ksi: float = 50.0,
        fu_ksi: float = 65.0,
        ubs: Optional[float] = None,
        coped_beam_rows: int = 1,
    ) -> Dict[str, Any]:
        """AISC 360-16 Section J4.3: Block Shear Rupture Strength (auto Ubs=0.5 for >=2-row coped beams)."""
        phi = 0.75
        if ubs is None:
            ubs_eff = 0.5 if coped_beam_rows >= 2 else 1.0
        else:
            ubs_eff = ubs
        rn1 = 0.60 * fu_ksi * anv_in2 + ubs_eff * fu_ksi * ant_in2
        rn2 = 0.60 * fy_ksi * agv_in2 + ubs_eff * fu_ksi * ant_in2
        rn_nom = min(rn1, rn2)
        phi_rn = phi * rn_nom
        dcr = ru_kips / phi_rn if phi_rn > 0 else float("inf")

        return {
            "ubs_used": ubs_eff,
            "rn_nominal_kips": round(rn_nom, 2),
            "phi_rn_kips": round(phi_rn, 2),
            "demand_ru_kips": round(ru_kips, 2),
            "dcr": round(dcr, 3),
            "is_adequate": dcr <= 1.0,
        }

    @staticmethod
    def aisc_fillet_weld(
        ru_kips: float,
        weld_size_sixteenths_in: float,
        weld_length_in: float,
        fexx_ksi: float = 70.0,
        load_angle_deg: float = 0.0,
        base_metal_thickness_in: Optional[float] = None,
        base_metal_fy_ksi: float = 50.0,
        base_metal_fu_ksi: float = 65.0,
    ) -> Dict[str, Any]:
        """AISC 360-16 Section J2.4 & J4.2: Fillet Weld + Base Metal Shear Check."""
        phi_weld = 0.75
        w_in = weld_size_sixteenths_in / 16.0
        effective_throat_in = (math.sqrt(2.0) / 2.0) * w_in
        dir_factor = 1.0 + 0.50 * (math.sin(math.radians(load_angle_deg)) ** 1.5) if load_angle_deg > 0 else 1.0
        fnw_ksi = 0.60 * fexx_ksi * dir_factor
        rn_weld = fnw_ksi * effective_throat_in * weld_length_in
        phi_rn_weld = phi_weld * rn_weld
        phi_rn_gov = phi_rn_weld

        if base_metal_thickness_in and base_metal_thickness_in > 0:
            agv = base_metal_thickness_in * weld_length_in
            phi_rn_bm_yield = 1.00 * 0.60 * base_metal_fy_ksi * agv
            phi_rn_bm_rupt = 0.75 * 0.60 * base_metal_fu_ksi * agv
            phi_rn_gov = min(phi_rn_weld, phi_rn_bm_yield, phi_rn_bm_rupt)

        dcr = ru_kips / phi_rn_gov if phi_rn_gov > 0 else float("inf")
        return {
            "effective_throat_in": round(effective_throat_in, 4),
            "phi_rn_weld_kips": round(phi_rn_weld, 2),
            "phi_rn_kips": round(phi_rn_gov, 2),
            "demand_ru_kips": round(ru_kips, 2),
            "dcr": round(dcr, 3),
            "is_adequate": dcr <= 1.0,
        }

    @staticmethod
    def aisc_bolt_combined_tension_shear_and_prying(
        tu_per_bolt_kips: float,
        vu_per_bolt_kips: float,
        bolt_dia_in: float,
        bolt_group: str = "A",
        threads_included: bool = True,
        flange_thickness_in: Optional[float] = None,
        b_dist_bolt_to_stem_in: float = 0.0,
        a_edge_dist_in: float = 0.0,
        tributary_width_p_in: float = 0.0,
        flange_fu_ksi: float = 65.0,
    ) -> Dict[str, Any]:
        """AISC 360-16 Eq. J3-3a Combined Tension & Shear + AISC Manual Part 9 Prying Action."""
        phi = 0.75
        ab = (math.pi / 4.0) * (bolt_dia_in ** 2)
        grp = bolt_group.upper().strip()
        fnt_ksi = 90.0 if grp in ("A", "A325") else 113.0
        fnv_ksi = (54.0 if threads_included else 68.0) if grp in ("A", "A325") else (68.0 if threads_included else 84.0)

        frv_ksi = vu_per_bolt_kips / ab
        phi_rn_shear = phi * fnv_ksi * ab
        if frv_ksi > phi * fnv_ksi:
            fnt_prime_ksi = 0.0
        else:
            fnt_prime_ksi = min(fnt_ksi, 1.3 * fnt_ksi - (fnt_ksi / (phi * fnv_ksi)) * frv_ksi)
        avail_tension_b_kips = phi * fnt_prime_ksi * ab

        prying_q_kips = 0.0
        t_min_no_prying_in = 0.0
        if flange_thickness_in and b_dist_bolt_to_stem_in > 0 and tributary_width_p_in > 0:
            a_capped = min(a_edge_dist_in, 1.25 * b_dist_bolt_to_stem_in)
            d_hole = bolt_dia_in + 0.0625
            b_prime = b_dist_bolt_to_stem_in - bolt_dia_in / 2.0
            a_prime = a_capped + bolt_dia_in / 2.0
            rho = b_prime / a_prime if a_prime > 0 else 0.0
            delta = 1.0 - d_hole / tributary_width_p_in
            t_min_no_prying_in = math.sqrt((4.0 * tu_per_bolt_kips * b_prime) / (0.90 * tributary_width_p_in * flange_fu_ksi))
            if flange_thickness_in < t_min_no_prying_in and avail_tension_b_kips > 0:
                tc = math.sqrt((4.0 * avail_tension_b_kips * b_prime) / (0.90 * tributary_width_p_in * flange_fu_ksi))
                alpha_p = min(1.0, max(0.0, (((tu_per_bolt_kips / avail_tension_b_kips) / ((flange_thickness_in / tc) ** 2)) - 1.0) / max(delta, 1e-6)))
                prying_q_kips = avail_tension_b_kips * delta * alpha_p * rho * ((flange_thickness_in / tc) ** 2)

        total_bolt_tension_kips = tu_per_bolt_kips + prying_q_kips
        dcr_tension = total_bolt_tension_kips / avail_tension_b_kips if avail_tension_b_kips > 0 else float("inf")
        dcr_shear = vu_per_bolt_kips / phi_rn_shear if phi_rn_shear > 0 else float("inf")
        dcr_gov = max(dcr_tension, dcr_shear)
        return {
            "modified_fnt_prime_ksi": round(fnt_prime_ksi, 2),
            "phi_rnt_available_kips": round(avail_tension_b_kips, 2),
            "prying_force_q_kips": round(prying_q_kips, 2),
            "t_min_zero_prying_in": round(t_min_no_prying_in, 4),
            "total_bolt_tension_kips": round(total_bolt_tension_kips, 2),
            "dcr": round(dcr_gov, 3),
            "is_adequate": dcr_gov <= 1.0,
        }

    @staticmethod
    def aisc341_strong_column_weak_beam(
        col_zc_list_in3: Sequence[float],
        col_fyc_ksi: float,
        col_puc_list_kips: Sequence[float],
        col_ag_list_in2: Sequence[float],
        beam_zb_list_in3: Sequence[float],
        beam_fyb_ksi: float,
        beam_ry: float = 1.1,
        beam_muv_list_kip_in: Optional[Sequence[float]] = None,
    ) -> Dict[str, Any]:
        """AISC 341-16 Section E3.4a Special Moment Frame Strong-Column/Weak-Beam check."""
        sum_mpc = 0.0
        for zc, puc, ag in zip(col_zc_list_in3, col_puc_list_kips, col_ag_list_in2):
            sum_mpc += zc * max(0.0, col_fyc_ksi - (puc / ag))
        muv_vals = list(beam_muv_list_kip_in) if beam_muv_list_kip_in else [0.0] * len(beam_zb_list_in3)
        sum_mpb = sum(1.1 * beam_ry * beam_fyb_ksi * zb + muv for zb, muv in zip(beam_zb_list_in3, muv_vals))
        ratio = sum_mpc / sum_mpb if sum_mpb > 0 else float("inf")
        return {
            "sum_mpc_kip_in": round(sum_mpc, 1),
            "sum_mpb_kip_in": round(sum_mpb, 1),
            "scwb_ratio": round(ratio, 3),
            "meets_aisc341_scwb": ratio > 1.0,
        }

    @staticmethod
    def asce7_diaphragm_and_collector_forces(
        story_forces_fx_kips: Sequence[float],
        story_weights_wx_kips: Sequence[float],
        sds: float,
        importance_ie: float = 1.0,
        omega_0: float = 2.5,
        diaphragm_length_L_ft: float = 100.0,
        diaphragm_depth_B_ft: float = 60.0,
    ) -> Dict[str, Any]:
        """ASCE 7-16 Section 12.10.1.1 Fpx Diaphragm Design Forces & 12.10.2.1 Omega_0 Collector Forces.

        Ordered from Level 1 (bottom) to Roof (top), or pass top-down consistently via cumulative sums
        from top down: here index 0 = top (roof) down to n-1 (lowest level) is standard for sum_{i=x}^n,
        so we accept bottom-to-top [level_1, ..., roof] and accumulate from roof down to level x!
        """
        n = len(story_forces_fx_kips)
        if n == 0 or n != len(story_weights_wx_kips):
            raise ValueError("story_forces_fx_kips and story_weights_wx_kips must have equal non-zero length")
        levels_out: List[Dict[str, Any]] = []
        cum_f = 0.0
        cum_w = 0.0
        # Iterate from top (roof = n-1) down to bottom (0)
        for idx in range(n - 1, -1, -1):
            fx = story_forces_fx_kips[idx]
            wx = story_weights_wx_kips[idx]
            cum_f += fx
            cum_w += wx
            fpx_raw = (cum_f / cum_w) * wx if cum_w > 0 else 0.0
            fpx_min = 0.20 * sds * importance_ie * wx
            fpx_max = 0.40 * sds * importance_ie * wx
            fpx_gov = max(fpx_min, min(fpx_raw, fpx_max))
            # ASCE 7-16 12.10.2.1 Collector force in SDC C-F
            collector_1 = omega_0 * fx
            collector_2 = max(fpx_min, min(omega_0 * fpx_raw, fpx_max))
            collector_gov = max(collector_1, collector_2)
            # Uniformly loaded simple-span flexible diaphragm unit shear & chord force
            unit_shear_plf = (fpx_gov * 1000.0) / (2.0 * diaphragm_depth_B_ft) if diaphragm_depth_B_ft > 0 else 0.0
            chord_force_kips = (fpx_gov * diaphragm_length_L_ft) / (8.0 * diaphragm_depth_B_ft) if diaphragm_depth_B_ft > 0 else 0.0
            levels_out.append({
                "level_index_from_base": idx + 1,
                "fpx_raw_kips": round(fpx_raw, 2),
                "fpx_min_kips": round(fpx_min, 2),
                "fpx_max_kips": round(fpx_max, 2),
                "fpx_governing_kips": round(fpx_gov, 2),
                "collector_omega0_force_kips": round(collector_gov, 2),
                "flexible_unit_shear_plf": round(unit_shear_plf, 1),
                "chord_tension_compression_kips": round(chord_force_kips, 2),
            })
        levels_out.reverse()
        return {"levels": levels_out}

    @staticmethod
    def rigid_diaphragm_torsion_additive(
        vy_kips: float,
        center_of_mass_x_ft: float,
        building_width_bx_ft: float,
        walls_x_ft: Sequence[float],
        walls_ky: Sequence[float],
        walls_kx: Optional[Sequence[float]] = None,
        walls_y_ft: Optional[Sequence[float]] = None,
        accidental_ecc_ratio: float = 0.05,
    ) -> Dict[str, Any]:
        """ASCE 7-16 Section 12.8.4.1 Rigid Diaphragm Shear Distribution (Additive-Only Torsion Rule)."""
        sum_ky = sum(walls_ky)
        if sum_ky <= 0:
            raise ValueError("Total lateral wall stiffness sum(ky) must be positive")
        cr_x = sum(k * x for x, k in zip(walls_x_ft, walls_ky)) / sum_ky
        jr = sum(k * ((x - cr_x) ** 2) for x, k in zip(walls_x_ft, walls_ky))
        if walls_kx and walls_y_ft:
            sum_kx = sum(walls_kx)
            if sum_kx > 0:
                cr_y = sum(k * y for y, k in zip(walls_y_ft, walls_kx)) / sum_kx
                jr += sum(k * ((y - cr_y) ** 2) for y, k in zip(walls_y_ft, walls_kx))

        e_real = center_of_mass_x_ft - cr_x
        e_acc = accidental_ecc_ratio * building_width_bx_ft
        mt_pos = vy_kips * (e_real + e_acc)
        mt_neg = vy_kips * (e_real - e_acc)

        wall_results = []
        for i, (xw, ky) in enumerate(zip(walls_x_ft, walls_ky)):
            v_direct = vy_kips * (ky / sum_ky)
            dx = xw - cr_x
            vt_1 = (mt_pos * ky * dx / jr) if jr > 0 else 0.0
            vt_2 = (mt_neg * ky * dx / jr) if jr > 0 else 0.0
            # ASCE 7-16 12.8.4.1: Torsional shear NEVER reduces direct shear (only additive >= 0)
            vt_additive = max(0.0, vt_1, vt_2)
            wall_results.append({
                "wall_index": i + 1,
                "v_direct_kips": round(v_direct, 3),
                "v_torsion_additive_kips": round(vt_additive, 3),
                "v_design_governing_kips": round(v_direct + vt_additive, 3),
            })
        return {
            "center_of_rigidity_x_ft": round(cr_x, 3),
            "polar_stiffness_jr": round(jr, 2),
            "eccentricity_real_ft": round(e_real, 3),
            "eccentricity_accidental_ft": round(e_acc, 3),
            "walls": wall_results,
        }

    @staticmethod
    def sdi_roof_deck_uplift_and_fasteners(
        dead_load_psf: float,
        wind_uplift_suction_psf: float,
        tributary_area_per_fastener_sqft: float,
        diaphragm_shear_per_fastener_lbf: float,
        phi_tn_fastener_pullover_lbf: float,
        phi_vn_fastener_shear_lbf: float,
        design_method: str = "LRFD",
    ) -> Dict[str, Any]:
        """ASCE 7-16 Roof Deck Net Wind Uplift (0.9D + 1.0W LRFD vs 0.6D + 0.6W ASD) & AISI S100 Fastener Interaction."""
        method = design_method.upper().strip()
        if method == "LRFD":
            net_uplift_psf = max(0.0, 1.0 * abs(wind_uplift_suction_psf) - 0.9 * dead_load_psf)
        else:
            net_uplift_psf = max(0.0, 0.6 * abs(wind_uplift_suction_psf) - 0.6 * dead_load_psf)

        tu_fastener_lbf = net_uplift_psf * tributary_area_per_fastener_sqft
        vu_fastener_lbf = abs(diaphragm_shear_per_fastener_lbf)
        ratio_t = tu_fastener_lbf / phi_tn_fastener_pullover_lbf if phi_tn_fastener_pullover_lbf > 0 else float("inf")
        ratio_v = vu_fastener_lbf / phi_vn_fastener_shear_lbf if phi_vn_fastener_shear_lbf > 0 else float("inf")
        interaction_elliptical = math.sqrt((ratio_t ** 2) + (ratio_v ** 2))
        dcr_gov = max(ratio_t, ratio_v, interaction_elliptical)
        return {
            "design_method": method,
            "net_uplift_pressure_psf": round(net_uplift_psf, 2),
            "fastener_tension_demand_lbf": round(tu_fastener_lbf, 1),
            "fastener_shear_demand_lbf": round(vu_fastener_lbf, 1),
            "interaction_dcr": round(dcr_gov, 3),
            "is_adequate": dcr_gov <= 1.0,
        }

    @staticmethod
    def aci318_anchor_to_concrete_breakout(
        nua_kips: float,
        vua_kips: float,
        hef_in: float,
        fc_psi: float,
        anchor_dia_in: float,
        num_anchors: int = 4,
        anc_in2: Optional[float] = None,
        min_edge_ca1_in: Optional[float] = None,
        cracked_concrete: bool = True,
        cast_in_anchor: bool = True,
        futa_ksi: float = 58.0,
    ) -> Dict[str, Any]:
        """ACI 318-19 Chapter 17 Concrete Breakout, Steel Rupture, Pryout & 5/3 Tension-Shear Interaction."""
        anco_in2 = 9.0 * (hef_in ** 2)
        anc_eff = anc_in2 if (anc_in2 and anc_in2 > 0) else anco_in2
        kc = 24.0 if cast_in_anchor else 17.0
        nb_lbs = kc * math.sqrt(fc_psi) * (hef_in ** 1.5)
        psi_ed_n = 1.0
        if min_edge_ca1_in is not None and min_edge_ca1_in < 1.5 * hef_in:
            psi_ed_n = 0.7 + 0.3 * (min_edge_ca1_in / (1.5 * hef_in))
        psi_c_n = 1.0 if cracked_concrete else (1.25 if cast_in_anchor else 1.40)
        ncbg_kips = ((anc_eff / anco_in2) * psi_ed_n * psi_c_n * nb_lbs) / 1000.0
        phi_ncb = 0.70 * ncbg_kips

        ase_in2 = 0.7854 * ((anchor_dia_in - (0.9743 / 8.0)) ** 2)
        phi_nsa = 0.75 * num_anchors * ase_in2 * futa_ksi
        phi_vsa = 0.65 * num_anchors * 0.60 * ase_in2 * futa_ksi
        kcp = 1.0 if hef_in < 2.5 else 2.0
        phi_vcp = 0.70 * kcp * ncbg_kips

        phi_nn = min(phi_ncb, phi_nsa)
        phi_vn = min(phi_vsa, phi_vcp)
        rn_ratio = nua_kips / phi_nn if phi_nn > 0 else float("inf")
        rv_ratio = vua_kips / phi_vn if phi_vn > 0 else float("inf")
        if rn_ratio <= 0.2:
            interaction = rv_ratio
        elif rv_ratio <= 0.2:
            interaction = rn_ratio
        else:
            interaction = (rn_ratio ** (5.0 / 3.0)) + (rv_ratio ** (5.0 / 3.0))
        dcr_gov = max(rn_ratio, rv_ratio, interaction)
        return {
            "phi_nn_governing_kips": round(phi_nn, 2),
            "phi_vn_governing_kips": round(phi_vn, 2),
            "tension_ratio": round(rn_ratio, 3),
            "shear_ratio": round(rv_ratio, 3),
            "interaction_ratio": round(interaction, 3),
            "dcr": round(dcr_gov, 3),
            "is_adequate": dcr_gov <= 1.0,
        }


class SuperElectricalKernel:
    """Power Systems, MV Neher-McGrath Duct-Banks, Cable Pulling, NEC, IEEE 80 & IEEE 485."""

    @staticmethod
    def short_circuit_mva_method(
        mva_sc_utility: float,
        transformer_mva: float,
        transformer_z_percent: float,
        voltage_kv_ll: float,
    ) -> Dict[str, Any]:
        """MVA Method for 3-Phase Symmetrical Bolted Fault Current calculation."""
        mva_tx = transformer_mva / (transformer_z_percent / 100.0)
        mva_fault = 1.0 / (1.0 / mva_sc_utility + 1.0 / mva_tx)
        i_sc_ka = (mva_fault * 1000.0) / (math.sqrt(3.0) * voltage_kv_ll * 1000.0)
        return {
            "fault_mva": round(mva_fault, 2),
            "transformer_mva_sc": round(mva_tx, 2),
            "short_circuit_current_ka": round(i_sc_ka, 3),
            "short_circuit_current_amps": round(i_sc_ka * 1000.0, 1),
        }

    @staticmethod
    def arc_flash_incident_energy(
        bolted_fault_ka: float,
        clearing_time_sec: float,
        working_distance_in: float = 18.0,
        voltage_v: float = 480.0,
    ) -> Dict[str, Any]:
        """IEEE 1584 Arc Flash Incident Energy estimation in cal/cm2."""
        dist_factor = (18.0 / working_distance_in) ** 2
        incident_energy_cal_cm2 = 1.5 * (bolted_fault_ka ** 0.85) * (clearing_time_sec / 0.1) * dist_factor
        afb_in = working_distance_in * math.sqrt(incident_energy_cal_cm2 / 1.2) if incident_energy_cal_cm2 > 0 else 0.0

        if incident_energy_cal_cm2 <= 1.2:
            ppe_cat = "Category 0 / Non-Arc Rated"
        elif incident_energy_cal_cm2 <= 4.0:
            ppe_cat = "Category 1 (4 cal/cm2)"
        elif incident_energy_cal_cm2 <= 8.0:
            ppe_cat = "Category 2 (8 cal/cm2)"
        elif incident_energy_cal_cm2 <= 25.0:
            ppe_cat = "Category 3 (25 cal/cm2)"
        elif incident_energy_cal_cm2 <= 40.0:
            ppe_cat = "Category 4 (40 cal/cm2)"
        else:
            ppe_cat = "DANGEROUS (> 40 cal/cm2) - No PPE Rated"

        return {
            "incident_energy_cal_cm2": round(incident_energy_cal_cm2, 2),
            "arc_flash_boundary_in": round(afb_in, 1),
            "ppe_category": ppe_cat,
        }

    @staticmethod
    def power_factor_correction(
        real_power_kw: float,
        current_pf: float,
        target_pf: float,
    ) -> Dict[str, Any]:
        """Calculates required kVAR capacitor bank to correct power factor."""
        if current_pf <= 0 or current_pf >= 1.0 or target_pf <= 0 or target_pf > 1.0:
            raise ValueError("Power factors must be strictly between 0 and 1.0")
        theta1 = math.acos(current_pf)
        theta2 = math.acos(target_pf)
        kvar_required = max(0.0, real_power_kw * (math.tan(theta1) - math.tan(theta2)))
        apparent_power_initial_kva = real_power_kw / current_pf
        apparent_power_final_kva = real_power_kw / target_pf
        return {
            "kvar_required": round(kvar_required, 2),
            "apparent_power_initial_kva": round(apparent_power_initial_kva, 2),
            "apparent_power_final_kva": round(apparent_power_final_kva, 2),
            "kva_capacity_released": round(apparent_power_initial_kva - apparent_power_final_kva, 2),
        }

    @staticmethod
    def neher_mcgrath_duct_bank(
        duct_coords_m: Sequence[Tuple[float, float]],
        rdc_ohm_per_m: float,
        r_ins_duct_k_m_per_w: float = 0.55,
        soil_rho_k_m_per_w: float = 0.90,
        duct_outer_dia_m: float = 0.14,
        tc_max_c: float = 90.0,
        ta_ambient_earth_c: float = 20.0,
        delta_td_dielectric_c: float = 0.5,
        load_factor: float = 1.0,
        yc_ys_ac_factor: float = 0.05,
        conductors_per_duct: int = 3,
    ) -> Dict[str, Any]:
        """NEC 310.15(C)(1) / IEEE 835 Neher-McGrath Underground Duct-Bank Ampacity with Kennelly Mutual Heating.

        `duct_coords_m`: Sequence of `(x_m, depth_below_grade_m)` with `depth > 0`.
        Identifies the thermally hottest (worst-case interior) duct automatically!
        """
        if not duct_coords_m or rdc_ohm_per_m <= 0:
            raise ValueError("duct_coords_m must be non-empty and rdc_ohm_per_m > 0")
        rac = rdc_ohm_per_m * (1.0 + yc_ys_ac_factor)
        loss_factor = 0.3 * load_factor + 0.7 * (load_factor ** 2)
        per_duct_results = []
        min_ampacity = float("inf")
        hottest_idx = 0

        for i, (xi, yi) in enumerate(duct_coords_m):
            if yi <= duct_outer_dia_m / 2.0:
                raise ValueError("Duct depth below grade yi must exceed duct radius")
            # Kennelly self earth thermal resistance (K*m/W) per core
            r_earth_self = (soil_rho_k_m_per_w / (2.0 * math.pi)) * math.log((4.0 * yi) / duct_outer_dia_m) * loss_factor
            # Kennelly mutual heating from all other loaded ducts j != i
            r_mutual = 0.0
            for j, (xj, yj) in enumerate(duct_coords_m):
                if i == j:
                    continue
                dij = math.hypot(xi - xj, yi - yj)
                dij_image = math.hypot(xi - xj, yi + yj)
                if dij > 1e-6:
                    r_mutual += (soil_rho_k_m_per_w / (2.0 * math.pi)) * math.log(dij_image / dij) * loss_factor

            # Total effective thermal resistance per phase conductor
            rca_eff = r_ins_duct_k_m_per_w + conductors_per_duct * (r_earth_self + r_mutual)
            num = max(0.0, tc_max_c - (ta_ambient_earth_c + delta_td_dielectric_c))
            ampacity_a = math.sqrt(num / (rac * rca_eff)) if rca_eff > 0 else 0.0
            if ampacity_a < min_ampacity:
                min_ampacity = ampacity_a
                hottest_idx = i
            per_duct_results.append({
                "duct_index": i + 1,
                "r_earth_self_k_m_w": round(r_earth_self, 4),
                "r_mutual_k_m_w": round(r_mutual, 4),
                "rca_effective_k_m_w": round(rca_eff, 4),
                "ampacity_amps": round(ampacity_a, 1),
            })

        return {
            "governing_hottest_duct_index": hottest_idx + 1,
            "governing_bank_ampacity_amps": round(min_ampacity, 1),
            "ducts": per_duct_results,
        }

    @staticmethod
    def cable_pulling_tension_and_swbp(
        segments: Sequence[Dict[str, Any]],
        cable_weight_lb_per_ft: float,
        friction_coeff_mu: float = 0.35,
        initial_reel_back_tension_lbf: float = 150.0,
        max_pulling_tension_limit_lbf: float = 5000.0,
        max_swbp_limit_lbf_per_ft: float = 1000.0,
        num_cables_in_duct: int = 3,
        weight_correction_wc: float = 1.15,
    ) -> Dict[str, Any]:
        """IEEE 1185 Underground Cable Pulling Tension & Sidewall Bearing Pressure (SWBP).

        Each segment in `segments`:
          - `{"type": "straight", "length_ft": L, "slope_deg": alpha}` (alpha > 0 uphill)
          - `{"type": "bend", "angle_deg": theta, "radius_ft": R}`
        """
        t_curr = max(0.0, initial_reel_back_tension_lbf)
        max_swbp_seen = 0.0
        w_total = cable_weight_lb_per_ft * num_cables_in_duct
        eff_mu = friction_coeff_mu * (weight_correction_wc if num_cables_in_duct >= 3 else 1.0)
        trace = []

        for idx, seg in enumerate(segments):
            kind = str(seg.get("type", "straight")).lower()
            if kind == "straight":
                length_ft = float(seg.get("length_ft", 0.0))
                slope_rad = math.radians(float(seg.get("slope_deg", 0.0)))
                delta_t = w_total * length_ft * (eff_mu * math.cos(slope_rad) + math.sin(slope_rad))
                t_curr = max(0.0, t_curr + delta_t)
                swbp = 0.0
            else:
                theta_rad = math.radians(abs(float(seg.get("angle_deg", 90.0))))
                radius_ft = float(seg.get("radius_ft", 3.0))
                if radius_ft <= 0:
                    raise ValueError("Bend radius_ft must be positive")
                t_curr = t_curr * math.exp(eff_mu * theta_rad)
                if num_cables_in_duct == 1:
                    swbp = t_curr / radius_ft
                else:
                    swbp = ((3.0 * weight_correction_wc - 2.0) * t_curr) / (3.0 * radius_ft)
                max_swbp_seen = max(max_swbp_seen, swbp)
            trace.append({
                "segment": idx + 1,
                "type": kind,
                "exit_tension_lbf": round(t_curr, 1),
                "swbp_lbf_per_ft": round(swbp, 1),
            })

        tension_dcr = t_curr / max_pulling_tension_limit_lbf if max_pulling_tension_limit_lbf > 0 else float("inf")
        swbp_dcr = max_swbp_seen / max_swbp_limit_lbf_per_ft if max_swbp_limit_lbf_per_ft > 0 else float("inf")
        return {
            "final_pulling_tension_lbf": round(t_curr, 1),
            "max_swbp_lbf_per_ft": round(max_swbp_seen, 1),
            "tension_dcr": round(tension_dcr, 3),
            "swbp_dcr": round(swbp_dcr, 3),
            "is_acceptable": tension_dcr <= 1.0 and swbp_dcr <= 1.0,
            "segments": trace,
        }

    @staticmethod
    def nec_feeder_branch_compliance(
        continuous_amps: float,
        noncontinuous_amps: float,
        base_ampacity_90c: float,
        ampacity_75c_terminal_cap: float,
        ambient_temp_factor: float,
        conduit_fill_factor: float,
        length_ft: float,
        r_ohm_per_1000ft: float,
        x_ohm_per_1000ft: float,
        voltage_v: float = 480.0,
        phases: int = 3,
        power_factor: float = 0.85,
        upstream_feeder_vd_pct: float = 0.0,
        equipment_sccr_ka: float = 65.0,
        available_fault_ka: float = 25.0,
        voltage_to_ground_v: float = 277.0,
        nec_110_26_condition: int = 2,
    ) -> Dict[str, Any]:
        """NEC 210/215/310.15/110.9/110.14(C)/110.26 Complete Electrical Hard-Gate Audit."""
        total_operating_amps = continuous_amps + noncontinuous_amps
        nec_design_amps = 1.25 * continuous_amps + 1.00 * noncontinuous_amps
        derated_ampacity = base_ampacity_90c * ambient_temp_factor * conduit_fill_factor
        effective_allowable_amps = min(derated_ampacity, ampacity_75c_terminal_cap)

        sin_phi = math.sqrt(max(0.0, 1.0 - power_factor ** 2))
        z_eff = r_ohm_per_1000ft * power_factor + x_ohm_per_1000ft * sin_phi
        mult = math.sqrt(3.0) if phases == 3 else 2.0
        vd_volts = (mult * total_operating_amps * z_eff * length_ft) / 1000.0
        vd_pct = (vd_volts / voltage_v) * 100.0 if voltage_v > 0 else float("inf")
        combined_vd_pct = upstream_feeder_vd_pct + vd_pct

        # NEC Table 110.26(A)(1) Working Space Depth
        if voltage_to_ground_v <= 150:
            ws_depth_ft = 3.0
        elif voltage_to_ground_v <= 600:
            ws_depth_ft = {1: 3.0, 2: 3.5, 3: 4.0}.get(nec_110_26_condition, 3.5)
        else:
            ws_depth_ft = {1: 3.0, 2: 4.0, 3: 5.0}.get(nec_110_26_condition, 4.0)

        ampacity_ok = effective_allowable_amps >= nec_design_amps
        vd_ok = (vd_pct <= 3.0) and (combined_vd_pct <= 5.0)
        sccr_ok = equipment_sccr_ka >= available_fault_ka
        return {
            "nec_125pct_design_amps": round(nec_design_amps, 2),
            "effective_allowable_amps": round(effective_allowable_amps, 2),
            "voltage_drop_volts": round(vd_volts, 3),
            "voltage_drop_pct": round(vd_pct, 3),
            "combined_feeder_branch_vd_pct": round(combined_vd_pct, 3),
            "nec_110_26_min_depth_ft": ws_depth_ft,
            "nec_110_26_min_width_in": 30.0,
            "nec_110_26_min_headroom_ft": 6.5,
            "ampacity_ok": ampacity_ok,
            "voltage_drop_ok": vd_ok,
            "sccr_ok": sccr_ok,
            "all_hard_gates_pass": ampacity_ok and vd_ok and sccr_ok,
        }

    @staticmethod
    def ieee80_substation_ground_grid(
        soil_rho_ohm_m: float,
        crushed_rock_rho_s_ohm_m: float,
        crushed_rock_hs_m: float,
        fault_clearing_time_sec: float,
        grid_area_m2: float,
        total_buried_conductor_length_m: float,
        grid_depth_h_m: float = 0.5,
        body_weight_kg: int = 50,
    ) -> Dict[str, Any]:
        """IEEE 80-2013 Substation Grounding Touch/Step Tolerable Voltages & Sverak Grid Resistance."""
        cs = 1.0 - (0.09 * (1.0 - soil_rho_ohm_m / crushed_rock_rho_s_ohm_m)) / (2.0 * crushed_rock_hs_m + 0.09)
        coeff = 0.116 if body_weight_kg == 50 else 0.157
        e_touch_limit_v = (1000.0 + 1.5 * cs * crushed_rock_rho_s_ohm_m) * (coeff / math.sqrt(fault_clearing_time_sec))
        e_step_limit_v = (1000.0 + 6.0 * cs * crushed_rock_rho_s_ohm_m) * (coeff / math.sqrt(fault_clearing_time_sec))
        # Sverak equation for grid resistance Rg
        inv_lt = 1.0 / total_buried_conductor_length_m
        term_area = 1.0 / math.sqrt(20.0 * grid_area_m2)
        rg_ohm = soil_rho_ohm_m * (inv_lt + term_area * (1.0 + 1.0 / (1.0 + grid_depth_h_m * math.sqrt(20.0 / grid_area_m2))))
        return {
            "surface_layer_derating_cs": round(cs, 4),
            "tolerable_touch_voltage_v": round(e_touch_limit_v, 1),
            "tolerable_step_voltage_v": round(e_step_limit_v, 1),
            "sverak_grid_resistance_ohm": round(rg_ohm, 4),
        }

    @staticmethod
    def ieee485_ups_battery_sizing(
        load_kw: float,
        backup_minutes: float,
        inverter_efficiency: float = 0.94,
        nominal_dc_voltage_v: float = 480.0,
        aging_factor: float = 1.25,
        temp_correction_factor: float = 1.04,
        design_margin_factor: float = 1.10,
    ) -> Dict[str, Any]:
        """IEEE 485 Stationary Battery Sizing with Aging (1.25), Temperature, and Design Margins."""
        dc_kw = load_kw / inverter_efficiency
        dc_amps = (dc_kw * 1000.0) / nominal_dc_voltage_v
        hours = backup_minutes / 60.0
        raw_ah = dc_amps * hours
        combined_factor = aging_factor * temp_correction_factor * design_margin_factor
        required_ah = raw_ah * combined_factor
        required_kwh = (dc_kw * hours) * combined_factor
        return {
            "dc_discharge_amps": round(dc_amps, 2),
            "combined_ieee485_multiplier": round(combined_factor, 4),
            "required_rated_ah": round(required_ah, 1),
            "required_rated_kwh": round(required_kwh, 2),
        }


class SuperGeotechKernel:
    """Deep Foundations, Retaining Walls (with Kern), Primary+Secondary Consolidation, Bearing & Spillways."""

    @staticmethod
    def deep_pile_capacity(
        diameter_ft: float,
        length_ft: float,
        spt_n_avg: float,
        spt_n_tip: float,
        is_cohesionless: bool = True,
        cu_psf: float = 0.0,
        factor_of_safety: float = 2.5,
        group_rows: int = 1,
        group_cols: int = 1,
        pile_spacing_ft: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Axial single-pile & Converse-Labarre pile-group capacity."""
        radius_ft = diameter_ft / 2.0
        area_tip_ft2 = math.pi * (radius_ft ** 2)
        perimeter_ft = math.pi * diameter_ft

        if is_cohesionless:
            qp_ksf = min(0.8 * spt_n_tip * (length_ft / diameter_ft), 8.0 * spt_n_tip)
            qp_kips = qp_ksf * area_tip_ft2
            fs_ksf = 0.04 * spt_n_avg
            qs_kips = fs_ksf * perimeter_ft * length_ft
        else:
            qp_ksf = (9.0 * cu_psf) / 1000.0
            qp_kips = qp_ksf * area_tip_ft2
            alpha = 0.55 if cu_psf <= 4000.0 else max(0.35, 0.55 - 0.1 * ((cu_psf - 4000.0) / 2000.0))
            fs_ksf = (alpha * cu_psf) / 1000.0
            qs_kips = fs_ksf * perimeter_ft * length_ft

        q_ult_kips = qp_kips + qs_kips
        q_allow_kips = q_ult_kips / factor_of_safety

        eta_group = 1.0
        n_piles = group_rows * group_cols
        if n_piles > 1:
            s_ft = pile_spacing_ft if (pile_spacing_ft and pile_spacing_ft > 0) else 3.0 * diameter_ft
            theta_deg = math.degrees(math.atan(diameter_ft / s_ft))
            eta_group = max(0.4, 1.0 - (theta_deg / 90.0) * (((group_cols - 1) * group_rows + (group_rows - 1) * group_cols) / n_piles))

        return {
            "end_bearing_kips": round(qp_kips, 2),
            "skin_friction_kips": round(qs_kips, 2),
            "ultimate_capacity_kips": round(q_ult_kips, 2),
            "allowable_capacity_kips": round(q_allow_kips, 2),
            "factor_of_safety": factor_of_safety,
            "group_efficiency_eta": round(eta_group, 4),
            "group_allowable_capacity_kips": round(q_allow_kips * n_piles * eta_group, 2),
        }

    @staticmethod
    def retaining_wall_stability(
        gamma_soil_pcf: float,
        phi_soil_deg: float,
        h_wall_ft: float,
        b_base_ft: float,
        stem_thickness_ft: float = 1.0,
        footing_thickness_ft: float = 1.5,
        toe_length_ft: float = 2.0,
        mu_friction: float = 0.45,
        unit_weight_concrete_pcf: float = 150.0,
        min_fs_overturn: float = 2.0,
        min_fs_sliding: float = 1.5,
    ) -> Dict[str, Any]:
        """Rankine active earth pressure, overturning (FS>=2.0), sliding (FS>=1.5), and Kern (e<=B/6) bearing check."""
        phi_rad = math.radians(phi_soil_deg)
        ka = (1.0 - math.sin(phi_rad)) / (1.0 + math.sin(phi_rad))

        pa_lbf = 0.5 * gamma_soil_pcf * (h_wall_ft ** 2) * ka
        overturning_moment_ft_lb = pa_lbf * (h_wall_ft / 3.0)

        h_stem = h_wall_ft - footing_thickness_ft
        w_stem = stem_thickness_ft * h_stem * unit_weight_concrete_pcf
        x_stem = toe_length_ft + stem_thickness_ft / 2.0

        w_base = b_base_ft * footing_thickness_ft * unit_weight_concrete_pcf
        x_base = b_base_ft / 2.0

        heel_length_ft = max(0.0, b_base_ft - toe_length_ft - stem_thickness_ft)
        w_soil_heel = heel_length_ft * h_stem * gamma_soil_pcf
        x_soil = toe_length_ft + stem_thickness_ft + heel_length_ft / 2.0

        total_w = w_stem + w_base + w_soil_heel
        resisting_moment_ft_lb = (w_stem * x_stem) + (w_base * x_base) + (w_soil_heel * x_soil)

        fs_overturn = resisting_moment_ft_lb / overturning_moment_ft_lb if overturning_moment_ft_lb > 0 else float("inf")
        fr_lbf = mu_friction * total_w
        fs_slide = fr_lbf / pa_lbf if pa_lbf > 0 else float("inf")

        x_bar = (resisting_moment_ft_lb - overturning_moment_ft_lb) / total_w if total_w > 0 else 0.0
        eccentricity_ft = abs(b_base_ft / 2.0 - x_bar)
        kern_limit_ft = b_base_ft / 6.0
        within_kern = eccentricity_ft <= kern_limit_ft + 1e-9
        if within_kern:
            q_toe_psf = (total_w / b_base_ft) * (1.0 + (6.0 * eccentricity_ft) / b_base_ft)
            q_heel_psf = (total_w / b_base_ft) * (1.0 - (6.0 * eccentricity_ft) / b_base_ft)
        else:
            q_toe_psf = (2.0 * total_w) / (3.0 * max(x_bar, 1e-6))
            q_heel_psf = 0.0

        return {
            "ka_coefficient": round(ka, 4),
            "active_thrust_lb_per_ft": round(pa_lbf, 1),
            "fs_overturning": round(fs_overturn, 2),
            "fs_sliding": round(fs_slide, 2),
            "eccentricity_ft": round(eccentricity_ft, 3),
            "kern_limit_b_over_6_ft": round(kern_limit_ft, 3),
            "is_within_kern": within_kern,
            "q_toe_psf": round(q_toe_psf, 1),
            "q_heel_psf": round(q_heel_psf, 1),
            "is_stable": fs_overturn >= min_fs_overturn and fs_slide >= min_fs_sliding and within_kern,
        }

    @staticmethod
    def consolidation_primary_and_secondary(
        layer_thickness_ft: float,
        e0_void_ratio: float,
        sigma_v0_psf: float,
        delta_sigma_psf: float,
        cc_compression_index: float,
        cr_recompression_index: float = 0.05,
        sigma_p_preconsolidation_psf: Optional[float] = None,
        c_alpha_secondary: float = 0.0,
        t_end_primary_yr: float = 2.0,
        t_service_life_yr: float = 25.0,
    ) -> Dict[str, Any]:
        """Terzaghi 1D Primary (NC & OC) + Mesri Secondary Compression Clay Settlement (in inches)."""
        h_in = layer_thickness_ft * 12.0
        sigma_f = sigma_v0_psf + delta_sigma_psf
        sp = sigma_p_preconsolidation_psf if sigma_p_preconsolidation_psf is not None else sigma_v0_psf

        if sp <= sigma_v0_psf:
            sc_in = (cc_compression_index * h_in / (1.0 + e0_void_ratio)) * math.log10(sigma_f / sigma_v0_psf)
            state = "Normally Consolidated (NC)"
        elif sigma_f <= sp:
            sc_in = (cr_recompression_index * h_in / (1.0 + e0_void_ratio)) * math.log10(sigma_f / sigma_v0_psf)
            state = "Overconsolidated (OC Stage I)"
        else:
            sc_in = (h_in / (1.0 + e0_void_ratio)) * (
                cr_recompression_index * math.log10(sp / sigma_v0_psf)
                + cc_compression_index * math.log10(sigma_f / sp)
            )
            state = "Overconsolidated Transitioning to NC"

        ss_in = 0.0
        if c_alpha_secondary > 0 and t_service_life_yr > t_end_primary_yr > 0:
            delta_e_primary = (sc_in / h_in) * (1.0 + e0_void_ratio)
            ep = max(0.1, e0_void_ratio - delta_e_primary)
            ss_in = (c_alpha_secondary * h_in / (1.0 + ep)) * math.log10(t_service_life_yr / t_end_primary_yr)

        return {
            "stress_state": state,
            "primary_settlement_in": round(sc_in, 3),
            "secondary_settlement_in": round(ss_in, 3),
            "total_settlement_in": round(sc_in + ss_in, 3),
        }

    @staticmethod
    def undrained_vs_drained_bearing_capacity(
        width_b_ft: float,
        length_l_ft: float,
        depth_df_ft: float,
        gamma_psf: float,
        condition: str = "drained",
        su_psf: float = 0.0,
        c_prime_psf: float = 0.0,
        phi_prime_deg: float = 30.0,
        factor_of_safety: float = 3.0,
    ) -> Dict[str, Any]:
        """Meyerhof/Vesic Shallow Foundation Bearing Capacity (Short-Term Undrained phi=0 vs Drained c'-phi')."""
        b_over_l = min(width_b_ft, length_l_ft) / max(width_b_ft, length_l_ft)
        q_overburden = gamma_psf * depth_df_ft

        if condition.lower().strip() == "undrained":
            nc = 5.14
            sc = 1.0 + 0.2 * b_over_l
            dc = 1.0 + min(0.4, 0.4 * (depth_df_ft / width_b_ft))
            q_ult_psf = su_psf * nc * sc * dc + q_overburden
        else:
            phi_rad = math.radians(phi_prime_deg)
            if phi_prime_deg <= 1e-6:
                nq, nc, ngamma = 1.0, 5.14, 0.0
            else:
                nq = math.exp(math.pi * math.tan(phi_rad)) * (math.tan(math.radians(45.0 + phi_prime_deg / 2.0)) ** 2)
                nc = (nq - 1.0) / math.tan(phi_rad)
                ngamma = 2.0 * (nq + 1.0) * math.tan(phi_rad)
            sc = 1.0 + b_over_l * (nq / nc)
            sq = 1.0 + b_over_l * math.tan(phi_rad)
            sg = max(0.6, 1.0 - 0.4 * b_over_l)
            q_ult_psf = c_prime_psf * nc * sc + q_overburden * nq * sq + 0.5 * gamma_psf * width_b_ft * ngamma * sg

        q_net_ult = q_ult_psf - q_overburden
        q_allow_gross_psf = q_net_ult / factor_of_safety + q_overburden
        return {
            "condition": condition,
            "q_ult_gross_psf": round(q_ult_psf, 1),
            "q_allowable_gross_psf": round(q_allow_gross_psf, 1),
        }

    @staticmethod
    def stormwater_spillway_weir_and_freeboard(
        peak_inflow_cfs: float,
        weir_length_ft: float,
        crest_elevation_ft: float,
        top_of_dam_elevation_ft: float,
        weir_coeff_cw: float = 3.0,
        min_required_freeboard_ft: float = 1.5,
    ) -> Dict[str, Any]:
        """Emergency Spillway Weir Hydraulic Capacity Q = Cw * L * H^1.5 & Dam Freeboard Check."""
        available_total_head_ft = max(0.0, top_of_dam_elevation_ft - crest_elevation_ft)
        required_head_ft = (peak_inflow_cfs / (weir_coeff_cw * weir_length_ft)) ** (2.0 / 3.0)
        actual_freeboard_ft = available_total_head_ft - required_head_ft
        max_safe_head_ft = max(0.0, available_total_head_ft - min_required_freeboard_ft)
        safe_capacity_cfs = weir_coeff_cw * weir_length_ft * (max_safe_head_ft ** 1.5)
        return {
            "required_surcharge_head_ft": round(required_head_ft, 3),
            "max_water_surface_elev_ft": round(crest_elevation_ft + required_head_ft, 3),
            "actual_freeboard_ft": round(actual_freeboard_ft, 3),
            "safe_capacity_with_freeboard_cfs": round(safe_capacity_cfs, 1),
            "passes_freeboard": actual_freeboard_ft >= min_required_freeboard_ft - 1e-9,
        }


class SuperMechPipingKernel:
    """ASME B31.3 Piping, PCW Data-Center Flushing, Pump NPSH, Psychrometrics, Valve Authority & FDS CFD."""

    @staticmethod
    def asme_b31_pipe_wall_thickness(
        internal_pressure_psi: float,
        outer_diameter_in: float,
        allowable_stress_s_psi: float,
        joint_efficiency_e: float = 1.0,
        y_factor: float = 0.4,
        corrosion_allowance_in: float = 0.0625,
        mill_tolerance_percent: float = 12.5,
    ) -> Dict[str, Any]:
        """ASME B31.3 Process Piping Minimum Required Wall Thickness tm."""
        denom = 2.0 * (allowable_stress_s_psi * joint_efficiency_e + internal_pressure_psi * y_factor)
        t_pressure_in = (internal_pressure_psi * outer_diameter_in) / denom
        t_min_in = t_pressure_in + corrosion_allowance_in
        t_nominal_req_in = t_min_in / (1.0 - mill_tolerance_percent / 100.0)
        return {
            "pressure_thickness_in": round(t_pressure_in, 4),
            "minimum_wall_thickness_in": round(t_min_in, 4),
            "nominal_required_thickness_in": round(t_nominal_req_in, 4),
        }

    @staticmethod
    def npsha_calculation(
        atmospheric_pressure_psia: float,
        static_suction_head_ft: float,
        friction_head_loss_ft: float,
        vapor_pressure_psia: float,
        specific_gravity: float = 1.0,
        npshr_pump_ft: float = 0.0,
        safety_margin_ft: float = 3.0,
    ) -> Dict[str, Any]:
        """Net Positive Suction Head Available (NPSHa) & Cavitation Margin Check."""
        h_atm_ft = (atmospheric_pressure_psia * 2.3067) / specific_gravity
        h_vap_ft = (vapor_pressure_psia * 2.3067) / specific_gravity
        npsha_ft = h_atm_ft + static_suction_head_ft - friction_head_loss_ft - h_vap_ft
        req_ft = (npshr_pump_ft + safety_margin_ft) if npshr_pump_ft > 0 else 5.0
        return {
            "atmospheric_head_ft": round(h_atm_ft, 2),
            "vapor_pressure_head_ft": round(h_vap_ft, 2),
            "npsha_ft": round(npsha_ft, 2),
            "required_npsha_with_margin_ft": round(req_ft, 2),
            "is_cavitation_risk": npsha_ft < req_ft,
        }

    @staticmethod
    def fds_cfd_mesh_resolution(
        heat_release_rate_kw: float,
        cell_size_m: float,
        ambient_density_kg_m3: float = 1.204,
        ambient_cp_kj_kg_k: float = 1.005,
        ambient_temp_k: float = 293.15,
        gravity_m_s2: float = 9.81,
    ) -> Dict[str, Any]:
        """Fire Dynamics Simulator (FDS) characteristic fire diameter D* and dx/D*."""
        denom = ambient_density_kg_m3 * ambient_cp_kj_kg_k * ambient_temp_k * math.sqrt(gravity_m_s2)
        d_star_m = (heat_release_rate_kw / denom) ** 0.40
        resolution_ratio = cell_size_m / d_star_m
        is_adequate = 0.04 <= resolution_ratio <= 0.25
        return {
            "characteristic_fire_diameter_m": round(d_star_m, 3),
            "mesh_cell_size_m": round(cell_size_m, 4),
            "dx_over_dstar_ratio": round(resolution_ratio, 4),
            "mesh_quality": "Adequate LES Resolution" if is_adequate else "Mesh Too Coarse or Unnecessarily Fine",
        }

    @staticmethod
    def datacenter_pcw_flush_plan(
        pipe_inner_dia_in: float,
        pipe_total_length_ft: float,
        min_velocity_override_fps: Optional[float] = None,
        kinematic_viscosity_ft2_s: float = 1.08e-5,
        required_volume_turnovers: int = 3,
    ) -> Dict[str, Any]:
        """Data Center Process Cooling Water (PCW) Hydro/Chemical Flushing Sizing & MOP Verification."""
        if pipe_inner_dia_in <= 0:
            raise ValueError("pipe_inner_dia_in must be positive")
        if min_velocity_override_fps is not None:
            v_req_fps = min_velocity_override_fps
        elif pipe_inner_dia_in < 2.0:
            v_req_fps = 4.0
        elif pipe_inner_dia_in <= 10.0:
            v_req_fps = 7.0
        else:
            v_req_fps = 10.0

        req_gpm = (v_req_fps * (pipe_inner_dia_in ** 2)) / 0.4085
        d_ft = pipe_inner_dia_in / 12.0
        reynolds = (v_req_fps * d_ft) / kinematic_viscosity_ft2_s
        pipe_vol_gal = (math.pi / 4.0) * (d_ft ** 2) * pipe_total_length_ft * 7.48052
        total_flush_water_gal = pipe_vol_gal * required_volume_turnovers
        min_flush_duration_min = total_flush_water_gal / req_gpm if req_gpm > 0 else 0.0

        return {
            "required_flush_velocity_fps": round(v_req_fps, 2),
            "required_pump_flow_gpm": round(req_gpm, 1),
            "reynolds_number": round(reynolds, 0),
            "is_fully_turbulent": reynolds >= 10_000.0,
            "single_pass_volume_gal": round(pipe_vol_gal, 1),
            "total_turnover_flush_gal": round(total_flush_water_gal, 1),
            "min_circulation_minutes": round(min_flush_duration_min, 1),
            "mandatory_bypasses": ["Chillers", "CRAH/CDU Coils", "PICV/Control Valves", "Ultrasonic/Turbine Flowmeters"],
        }

    @staticmethod
    def psychrometric_coil_balance(
        airflow_cfm: float,
        entering_db_f: float,
        entering_rh_pct: float,
        leaving_db_f: float,
        leaving_rh_pct: float,
        elevation_ft: float = 0.0,
    ) -> Dict[str, Any]:
        """ASHRAE Psychrometric Moist-Air Mass & Enthalpy Cooling-Coil Balance."""
        patm_psi = 14.696 * ((1.0 - 6.8754e-6 * elevation_ft) ** 5.2559)

        def state(t_f: float, rh_pct: float) -> Tuple[float, float, float]:
            t_c = (t_f - 32.0) * (5.0 / 9.0)
            p_ws_kpa = 0.61078 * math.exp((17.27 * t_c) / (t_c + 237.3))
            p_ws_psi = p_ws_kpa * 0.1450377
            pw = (rh_pct / 100.0) * p_ws_psi
            w = 0.621945 * pw / max(1e-6, patm_psi - pw)
            h_btu_lb = 0.240 * t_f + w * (1061.0 + 0.444 * t_f)
            v_ft3_lb = (0.370486 * (t_f + 459.67) * (1.0 + 1.607858 * w)) / patm_psi
            return w, h_btu_lb, v_ft3_lb

        w1, h1, v1 = state(entering_db_f, entering_rh_pct)
        w2, h2, _ = state(leaving_db_f, leaving_rh_pct)
        m_da_lb_hr = (airflow_cfm * 60.0) / v1
        q_total_btuh = m_da_lb_hr * (h1 - h2)
        q_sensible_btuh = m_da_lb_hr * (0.240 + 0.444 * 0.5 * (w1 + w2)) * (entering_db_f - leaving_db_f)
        q_latent_btuh = q_total_btuh - q_sensible_btuh
        condensate_lb_hr = max(0.0, m_da_lb_hr * (w1 - w2))
        return {
            "barometric_pressure_psia": round(patm_psi, 3),
            "dry_air_mass_flow_lb_hr": round(m_da_lb_hr, 1),
            "entering_enthalpy_btu_lb": round(h1, 2),
            "leaving_enthalpy_btu_lb": round(h2, 2),
            "total_cooling_btuh": round(q_total_btuh, 1),
            "total_cooling_tons": round(q_total_btuh / 12_000.0, 2),
            "sensible_heat_ratio_shr": round(q_sensible_btuh / q_total_btuh, 3) if abs(q_total_btuh) > 0 else 0.0,
            "condensate_gph": round(condensate_lb_hr / 8.34, 2),
        }

    @staticmethod
    def hydronic_control_valve_authority(
        flow_gpm: float,
        valve_cv: float,
        circuit_non_valve_dp_psi: float,
        specific_gravity: float = 1.0,
    ) -> Dict[str, Any]:
        """Hydronic Control Valve Pressure Drop & Valve Authority N = dPv / (dPv + dPsys)."""
        if valve_cv <= 0:
            raise ValueError("valve_cv must be positive")
        dp_valve_psi = specific_gravity * ((flow_gpm / valve_cv) ** 2)
        authority_n = dp_valve_psi / (dp_valve_psi + circuit_non_valve_dp_psi) if (dp_valve_psi + circuit_non_valve_dp_psi) > 0 else 1.0
        return {
            "valve_dp_open_psi": round(dp_valve_psi, 2),
            "valve_authority_n": round(authority_n, 3),
            "has_good_authority": 0.25 <= authority_n <= 0.70,
        }

    @staticmethod
    def asme_b31_thermal_expansion_loop(
        straight_run_ft: float,
        delta_temp_f: float,
        pipe_outer_dia_in: float,
        alpha_in_per_in_f: float = 6.5e-6,
        elastic_modulus_psi: float = 27_900_000.0,
        allowable_stress_range_sa_psi: float = 20_000.0,
    ) -> Dict[str, Any]:
        """ASME B31.3 Thermal Expansion Delta_L & Guided Cantilever Minimum Offset Leg Length."""
        delta_in = alpha_in_per_in_f * (straight_run_ft * 12.0) * abs(delta_temp_f)
        l_min_in = math.sqrt((3.0 * elastic_modulus_psi * pipe_outer_dia_in * delta_in) / allowable_stress_range_sa_psi)
        l_min_ft = l_min_in / 12.0
        return {
            "thermal_expansion_in": round(delta_in, 3),
            "min_guided_cantilever_leg_ft": round(l_min_ft, 2),
            "recommended_u_loop_height_ft": round(l_min_ft / math.sqrt(2.0), 2),
        }

    @staticmethod
    def darcy_weisbach_head_loss(
        flow_gpm: float,
        pipe_inner_dia_in: float,
        length_ft: float,
        roughness_in: float = 0.0018,
        kinematic_viscosity_ft2_s: float = 1.08e-5,
        minor_loss_sum_k: float = 0.0,
    ) -> Dict[str, Any]:
        """Darcy-Weisbach Major + Minor Pipe Head Loss using Swamee-Jain turbulent / 64/Re laminar."""
        if pipe_inner_dia_in <= 0:
            raise ValueError("pipe_inner_dia_in must be positive")
        d_ft = pipe_inner_dia_in / 12.0
        area_ft2 = (math.pi / 4.0) * (d_ft ** 2)
        q_cfs = flow_gpm / 448.831
        v_fps = q_cfs / area_ft2
        re_num = (v_fps * d_ft) / kinematic_viscosity_ft2_s if v_fps > 0 else 0.0
        if re_num <= 0:
            f = 0.0
        elif re_num < 2300.0:
            f = 64.0 / re_num
        else:
            rel_rough = (roughness_in / 12.0) / d_ft
            f = 0.25 / (math.log10(rel_rough / 3.7 + 5.74 / (re_num ** 0.9)) ** 2)
        vel_head_ft = (v_fps ** 2) / (2.0 * 32.174)
        hf_major_ft = f * (length_ft / d_ft) * vel_head_ft
        hf_minor_ft = minor_loss_sum_k * vel_head_ft
        total_hf_ft = hf_major_ft + hf_minor_ft
        return {
            "velocity_fps": round(v_fps, 3),
            "reynolds_number": round(re_num, 0),
            "friction_factor_f": round(f, 5),
            "head_loss_ft": round(total_hf_ft, 3),
            "pressure_drop_psi": round(total_hf_ft / 2.3067, 3),
        }

    @staticmethod
    def hazen_williams_head_loss(
        flow_gpm: float,
        pipe_inner_dia_in: float,
        c_factor: float = 120.0,
        length_ft: float = 100.0,
    ) -> Dict[str, Any]:
        """NFPA / Hazen-Williams Pipe Friction Loss (psi and ft of water)."""
        if pipe_inner_dia_in <= 0 or c_factor <= 0:
            raise ValueError("pipe_inner_dia_in and c_factor must be positive")
        psi_per_ft = (4.52 * (flow_gpm ** 1.85)) / ((c_factor ** 1.85) * (pipe_inner_dia_in ** 4.87))
        total_psi = psi_per_ft * length_ft
        return {
            "psi_per_ft": round(psi_per_ft, 5),
            "pressure_loss_psi": round(total_psi, 3),
            "head_loss_ft": round(total_psi * 2.3067, 3),
        }


class SuperPlumbingFireKernel:
    """NFPA 13 Sprinkler Hydraulics, NFPA 20 Fire Pumps & Water Hammer."""

    @staticmethod
    def nfpa20_fire_pump_acceptance_curve(
        rated_flow_gpm: float,
        rated_head_psi: float,
        test_flow_gpm: float,
        test_head_psi: float,
    ) -> Dict[str, Any]:
        """NFPA 20 Fire Pump Performance Tolerance Verification."""
        flow_ratio = test_flow_gpm / rated_flow_gpm
        if flow_ratio <= 0.05 or abs(flow_ratio - 1.0) <= 0.05:
            min_psi, max_psi = 1.00 * rated_head_psi, 1.40 * rated_head_psi
        elif flow_ratio >= 1.45:
            min_psi, max_psi = 0.65 * rated_head_psi, 1.40 * rated_head_psi
        else:
            min_psi = (1.00 - 0.35 * (flow_ratio - 1.0) / 0.5) * rated_head_psi
            max_psi = 1.40 * rated_head_psi
        passes = (test_head_psi >= min_psi) and (test_head_psi <= max_psi)
        return {
            "flow_ratio": round(flow_ratio, 3),
            "min_allowed_psi": round(min_psi, 1),
            "max_allowed_psi": round(max_psi, 1),
            "test_psi": round(test_head_psi, 1),
            "meets_nfpa20": passes,
        }

    @staticmethod
    def water_hammer_surge(
        flow_rate_gpm: float,
        pipe_inner_dia_in: float,
        wave_celerity_fps: float = 4000.0,
        fluid_density_slug_ft3: float = 1.94,
    ) -> Dict[str, Any]:
        """Joukowsky Equation for instantaneous valve closure pressure surge."""
        q_cfs = flow_rate_gpm / 448.831
        area_ft2 = (math.pi / 4.0) * ((pipe_inner_dia_in / 12.0) ** 2)
        velocity_fps = q_cfs / area_ft2
        delta_p_psi = (fluid_density_slug_ft3 * wave_celerity_fps * velocity_fps) / 144.0
        return {
            "steady_state_velocity_fps": round(velocity_fps, 2),
            "wave_celerity_fps": wave_celerity_fps,
            "surge_pressure_psi": round(delta_p_psi, 1),
        }

    @staticmethod
    def nfpa13_sprinkler_hydraulic_demand(
        density_gpm_sqft: float,
        remote_area_sqft: float,
        area_per_sprinkler_sqft: float,
        k_factor: float = 5.6,
        hose_stream_allowance_gpm: float = 250.0,
        elevation_loss_psi: float = 15.0,
        friction_loss_psi: float = 25.0,
        hydrant_static_psi: float = 80.0,
        hydrant_residual_psi: float = 60.0,
        hydrant_test_flow_gpm: float = 1200.0,
    ) -> Dict[str, Any]:
        """NFPA 13 Remote Area Sprinkler Demand + Hose Stream vs City Water Supply Curve (Q^1.85)."""
        num_heads = math.ceil(remote_area_sqft / area_per_sprinkler_sqft)
        q_per_head_min = density_gpm_sqft * area_per_sprinkler_sqft
        p_end_head_psi = max(7.0, (q_per_head_min / k_factor) ** 2)
        q_per_head_actual = k_factor * math.sqrt(p_end_head_psi)
        sprinkler_demand_gpm = num_heads * q_per_head_actual
        total_demand_gpm = sprinkler_demand_gpm + hose_stream_allowance_gpm
        required_supply_psi = p_end_head_psi + elevation_loss_psi + friction_loss_psi

        avail_psi = hydrant_static_psi - (hydrant_static_psi - hydrant_residual_psi) * ((total_demand_gpm / hydrant_test_flow_gpm) ** 1.85)
        margin_psi = avail_psi - required_supply_psi
        return {
            "num_design_sprinklers": num_heads,
            "end_head_pressure_psi": round(p_end_head_psi, 2),
            "sprinkler_flow_gpm": round(sprinkler_demand_gpm, 1),
            "total_demand_with_hose_gpm": round(total_demand_gpm, 1),
            "required_riser_base_psi": round(required_supply_psi, 2),
            "available_city_supply_psi": round(avail_psi, 2),
            "safety_margin_psi": round(margin_psi, 2),
            "fire_pump_required": margin_psi < 5.0,
        }


class SuperConstructionEconomicsKernel:
    """Rigging, LCOE, and NIST Handbook 135 25-Year Cooling-Tower LCCA."""

    @staticmethod
    def crane_rigging_sling_tension(
        load_weight_kips: float,
        number_of_legs: int = 2,
        sling_angle_from_horizontal_deg: float = 60.0,
    ) -> Dict[str, Any]:
        """Rigging sling leg tension with angular load factor multiplier."""
        if sling_angle_from_horizontal_deg <= 0 or sling_angle_from_horizontal_deg > 90:
            raise ValueError("Sling angle must be between 0 and 90 degrees")
        angle_rad = math.radians(sling_angle_from_horizontal_deg)
        multiplier = 1.0 / math.sin(angle_rad)
        tension_per_leg_kips = (load_weight_kips / number_of_legs) * multiplier
        is_safe_angle = sling_angle_from_horizontal_deg >= 45.0
        return {
            "load_multiplier": round(multiplier, 3),
            "tension_per_leg_kips": round(tension_per_leg_kips, 2),
            "is_recommended_angle": is_safe_angle,
            "warning": None if is_safe_angle else "Angles < 45 deg drastically multiply sling tension!",
        }

    @staticmethod
    def levelized_cost_of_energy(
        capex_usd: float,
        annual_opex_usd: float,
        annual_energy_kwh: float,
        discount_rate: float = 0.07,
        lifetime_years: int = 25,
    ) -> Dict[str, Any]:
        """Levelized Cost of Energy (LCOE in $/kWh) using capital recovery factor."""
        r = discount_rate
        n = lifetime_years
        crf = (r * ((1.0 + r) ** n)) / (((1.0 + r) ** n) - 1.0)
        annualized_capex = capex_usd * crf
        total_annualized_cost = annualized_capex + annual_opex_usd
        return {
            "capital_recovery_factor": round(crf, 5),
            "annualized_capex_usd": round(annualized_capex, 2),
            "total_annualized_cost_usd": round(total_annualized_cost, 2),
            "lcoe_usd_per_kwh": round(total_annualized_cost / annual_energy_kwh, 4),
        }

    @staticmethod
    def cooling_tower_25yr_lcca(
        capex_usd: float,
        condenser_flow_gpm: float,
        range_delta_t_f: float,
        cycles_of_concentration: float = 5.0,
        drift_pct_of_flow: float = 0.001,
        evap_factor: float = 0.00085,
        operating_hours_per_yr: float = 8760.0,
        average_load_factor: float = 0.75,
        rated_fan_kw: float = 75.0,
        pump_kw: float = 45.0,
        electricity_usd_per_kwh: float = 0.10,
        water_sewer_usd_per_kgal: float = 12.0,
        annual_chem_maint_usd: float = 15_000.0,
        real_discount_rate: float = 0.03,
        energy_real_escalation: float = 0.005,
        water_real_escalation: float = 0.015,
        study_years: int = 25,
    ) -> Dict[str, Any]:
        """NIST Handbook 135 25-Year Cooling-Tower LCCA with Exact Salt-Balance Blowdown & VFD Cube Law."""
        if cycles_of_concentration <= 1.0:
            raise ValueError("cycles_of_concentration must exceed 1.0")

        evap_gpm = condenser_flow_gpm * range_delta_t_f * evap_factor * average_load_factor
        drift_gpm = condenser_flow_gpm * (drift_pct_of_flow / 100.0)
        # Exact dissolved-solids balance: Blowdown = Evap / (CoC - 1) - Drift
        blowdown_gpm = max(0.0, (evap_gpm / (cycles_of_concentration - 1.0)) - drift_gpm)
        makeup_gpm = evap_gpm + blowdown_gpm + drift_gpm

        annual_makeup_gal = makeup_gpm * 60.0 * operating_hours_per_yr
        # VFD fan affinity cube law (bounded by min VFD speed floor 20%)
        fan_part_load_kw = rated_fan_kw * (max(0.20, average_load_factor) ** 3)
        annual_kwh = (fan_part_load_kw + pump_kw) * operating_hours_per_yr
        yr1_energy_usd = annual_kwh * electricity_usd_per_kwh
        yr1_water_usd = (annual_makeup_gal / 1000.0) * water_sewer_usd_per_kgal

        def upv_star(d: float, e: float, n: int) -> float:
            if abs(d - e) < 1e-9:
                return float(n)
            return ((1.0 + e) / (d - e)) * (1.0 - (((1.0 + e) / (1.0 + d)) ** n))

        pv_energy = yr1_energy_usd * upv_star(real_discount_rate, energy_real_escalation, study_years)
        pv_water = yr1_water_usd * upv_star(real_discount_rate, water_real_escalation, study_years)
        pv_maint = annual_chem_maint_usd * upv_star(real_discount_rate, 0.0, study_years)
        total_lcc = capex_usd + pv_energy + pv_water + pv_maint
        return {
            "evaporation_gpm": round(evap_gpm, 3),
            "blowdown_gpm": round(blowdown_gpm, 3),
            "makeup_gpm": round(makeup_gpm, 3),
            "annual_makeup_kgal": round(annual_makeup_gal / 1000.0, 1),
            "annual_energy_kwh": round(annual_kwh, 1),
            "pv_energy_usd": round(pv_energy, 2),
            "pv_water_usd": round(pv_water, 2),
            "pv_chem_maint_usd": round(pv_maint, 2),
            "total_25yr_lcc_usd": round(total_lcc, 2),
        }


class SuperEnvironmentalSanitaryKernel:
    """Environmental & Wastewater Engineering per EPA, Ten States Standards & Metcalf & Eddy."""

    @staticmethod
    def clarifier_loading_rates(
        flow_mgd: float,
        diameter_ft: float,
        side_water_depth_ft: float = 12.0,
    ) -> Dict[str, Any]:
        radius = diameter_ft / 2.0
        area_sqft = math.pi * (radius ** 2)
        weir_length_ft = math.pi * diameter_ft
        flow_gpd = flow_mgd * 1_000_000.0
        sor_gpd_sqft = flow_gpd / area_sqft
        wlr_gpd_ft = flow_gpd / weir_length_ft
        volume_gal = area_sqft * side_water_depth_ft * 7.48052
        detention_time_hours = (volume_gal / flow_gpd) * 24.0
        return {
            "surface_area_sqft": round(area_sqft, 1),
            "surface_overflow_rate_gpd_sqft": round(sor_gpd_sqft, 1),
            "weir_loading_rate_gpd_ft": round(wlr_gpd_ft, 1),
            "hydraulic_retention_time_hours": round(detention_time_hours, 2),
            "is_sor_acceptable": sor_gpd_sqft <= 1000.0,
        }

    @staticmethod
    def activated_sludge_kinetics(
        aeration_volume_gal: float,
        flow_mgd: float,
        influent_bod_mg_l: float,
        mlss_mg_l: float,
        waste_sludge_flow_gpd: float,
        waste_sludge_tss_mg_l: float,
        effluent_tss_mg_l: float = 15.0,
    ) -> Dict[str, Any]:
        flow_gpd = flow_mgd * 1_000_000.0
        solids_aeration_lbs = aeration_volume_gal * mlss_mg_l * 8.34 / 1_000_000.0
        solids_wasted_lbs = waste_sludge_flow_gpd * waste_sludge_tss_mg_l * 8.34 / 1_000_000.0
        solids_effluent_lbs = flow_gpd * effluent_tss_mg_l * 8.34 / 1_000_000.0
        total_solids_lost_lbs = solids_wasted_lbs + solids_effluent_lbs
        mcrt_days = solids_aeration_lbs / total_solids_lost_lbs if total_solids_lost_lbs > 0 else 0.0
        bod_applied_lbs_day = flow_mgd * influent_bod_mg_l * 8.34
        fm_ratio = bod_applied_lbs_day / solids_aeration_lbs if solids_aeration_lbs > 0 else 0.0
        return {
            "aeration_solids_lbs": round(solids_aeration_lbs, 1),
            "mcrt_days": round(mcrt_days, 2),
            "fm_ratio_lb_bod_per_lb_mlss": round(fm_ratio, 3),
        }


class SuperThermalEnergyKernel:
    """Thermal, Heat Exchanger LMTD & Building Envelope Physics per ASME & ASHRAE 90.1."""

    @staticmethod
    def heat_exchanger_lmtd(
        th_in: float,
        th_out: float,
        tc_in: float,
        tc_out: float,
        u_btu_hr_sqft_f: float,
        heat_duty_btu_hr: float,
        flow_arrangement: str = "counterflow",
    ) -> Dict[str, Any]:
        if flow_arrangement == "counterflow":
            dt1, dt2 = th_in - tc_out, th_out - tc_in
        else:
            dt1, dt2 = th_in - tc_in, th_out - tc_out
        if dt1 <= 0 or dt2 <= 0:
            raise ValueError("Temperature cross or invalid gradient")
        lmtd = dt1 if abs(dt1 - dt2) < 1e-4 else (dt1 - dt2) / math.log(dt1 / dt2)
        required_area_sqft = heat_duty_btu_hr / (u_btu_hr_sqft_f * lmtd)
        return {
            "delta_t1_f": round(dt1, 2),
            "delta_t2_f": round(dt2, 2),
            "lmtd_f": round(lmtd, 2),
            "required_area_sqft": round(required_area_sqft, 2),
        }

    @staticmethod
    def building_envelope_heat_loss(
        assembly_layers_r_values: List[float],
        surface_area_sqft: float,
        indoor_temp_f: float = 70.0,
        outdoor_design_temp_f: float = 10.0,
    ) -> Dict[str, Any]:
        r_total = sum(assembly_layers_r_values)
        if r_total <= 0:
            raise ValueError("Total R-value must be positive")
        u_factor = 1.0 / r_total
        heat_rate_btu_hr = u_factor * surface_area_sqft * (indoor_temp_f - outdoor_design_temp_f)
        return {
            "total_r_value": round(r_total, 2),
            "overall_u_factor": round(u_factor, 4),
            "design_heat_rate_btu_hr": round(heat_rate_btu_hr, 1),
        }


class SuperTransportationHighwayKernel:
    """AASHTO Geometric Highway & Transportation Design (Green Book)."""

    @staticmethod
    def stopping_sight_distance(
        design_speed_mph: float,
        perception_reaction_time_sec: float = 2.5,
        deceleration_rate_fps2: float = 11.2,
        roadway_grade_decimal: float = 0.0,
    ) -> Dict[str, Any]:
        v_fps = 1.47 * design_speed_mph
        d_reaction = v_fps * perception_reaction_time_sec
        d_braking = (design_speed_mph ** 2) / (30.0 * ((deceleration_rate_fps2 / 32.2) + roadway_grade_decimal))
        total_ssd_ft = d_reaction + d_braking
        return {
            "reaction_distance_ft": round(d_reaction, 1),
            "braking_distance_ft": round(d_braking, 1),
            "total_stopping_sight_distance_ft": round(total_ssd_ft, 1),
            "design_recommended_rounded_ft": math.ceil(total_ssd_ft / 5.0) * 5,
        }

    @staticmethod
    def minimum_horizontal_curve_radius(
        design_speed_mph: float,
        max_superelevation_rate_emax: float = 0.06,
        side_friction_factor_fmax: float = 0.12,
    ) -> Dict[str, Any]:
        r_min_ft = (design_speed_mph ** 2) / (15.0 * (max_superelevation_rate_emax + side_friction_factor_fmax))
        return {
            "design_speed_mph": design_speed_mph,
            "r_minimum_ft": round(r_min_ft, 1),
            "design_recommended_curve_radius_ft": math.ceil(r_min_ft / 10.0) * 10,
        }


class SuperAcousticsNoiseKernel:
    """Industrial Noise Control & Architectural Room Acoustics (Sabine RT60, ANSI S12.60)."""

    @staticmethod
    def free_field_sound_pressure(
        sound_power_level_lw_db: float,
        distance_meters: float,
        directivity_factor_q: float = 2.0,
    ) -> Dict[str, Any]:
        if distance_meters <= 0:
            raise ValueError("Distance must be positive")
        lp_db = sound_power_level_lw_db + 10.0 * math.log10(directivity_factor_q / (4.0 * math.pi * (distance_meters ** 2)))
        return {
            "sound_power_level_db": sound_power_level_lw_db,
            "distance_meters": distance_meters,
            "sound_pressure_level_lp_db": round(lp_db, 1),
            "osha_8hr_action_level_exceeded": lp_db >= 85.0,
        }

    @staticmethod
    def decibel_addition(decibel_levels: List[float]) -> float:
        if not decibel_levels:
            return 0.0
        sum_power = sum(10.0 ** (val / 10.0) for val in decibel_levels)
        return round(10.0 * math.log10(sum_power), 2)

    @staticmethod
    def sabine_reverberation_time(
        room_volume_ft3: float,
        total_absorption_sabins_ft2: float,
        max_rt60_limit_sec: float = 0.60,
    ) -> Dict[str, Any]:
        """Sabine Room Reverberation Time RT60 = 0.049 * V / A (Imperial) & ANSI S12.60 Check."""
        if total_absorption_sabins_ft2 <= 0:
            raise ValueError("total_absorption_sabins_ft2 must be positive")
        rt60_sec = (0.049 * room_volume_ft3) / total_absorption_sabins_ft2
        return {
            "rt60_sec": round(rt60_sec, 3),
            "meets_ansi_s12_60": rt60_sec <= max_rt60_limit_sec,
        }


class SuperSolarStorageKernel:
    """Solar Photovoltaic & Battery Energy Storage (BESS) per NEC 690 & IEEE 1547."""

    @staticmethod
    def pv_string_voc_cold_temp(
        rated_voc_stc_volts: float,
        modules_per_string: int,
        temp_coeff_voc_percent_per_c: float = -0.28,
        record_low_temp_c: float = -15.0,
    ) -> Dict[str, Any]:
        delta_t_c = record_low_temp_c - 25.0
        multiplier = 1.0 + (temp_coeff_voc_percent_per_c / 100.0) * delta_t_c
        max_module_voc_volts = rated_voc_stc_volts * multiplier
        string_max_voc_volts = max_module_voc_volts * modules_per_string
        return {
            "cold_temp_multiplier": round(multiplier, 4),
            "max_module_voc_volts": round(max_module_voc_volts, 2),
            "max_string_voc_volts": round(string_max_voc_volts, 2),
            "is_within_1000v_commercial_limit": string_max_voc_volts <= 1000.0,
            "is_within_1500v_utility_limit": string_max_voc_volts <= 1500.0,
        }


class SuperAdvancedDynamicsKernel:
    """Structural Dynamics & Seismic Drift Verification per ASCE 7-16 & Chopra."""

    @staticmethod
    def sdof_dynamic_properties(
        stiffness_kips_per_in: float,
        mass_kips: float,
    ) -> Dict[str, Any]:
        g_in_s2 = 386.4
        m_lbf_s2_in = mass_kips / g_in_s2
        omega_n = math.sqrt(stiffness_kips_per_in / m_lbf_s2_in)
        fn_hz = omega_n / (2.0 * math.pi)
        tn_sec = 1.0 / fn_hz if fn_hz > 0 else float("inf")
        return {
            "circular_frequency_rad_per_sec": round(omega_n, 2),
            "natural_frequency_hz": round(fn_hz, 3),
            "fundamental_period_sec": round(tn_sec, 3),
        }

    @staticmethod
    def asce7_story_drift_check(
        elastic_drift_delta_e_in: float,
        story_height_hsx_in: float,
        deflection_amplification_cd: float = 5.5,
        importance_factor_ie: float = 1.0,
        risk_category: str = "II",
    ) -> Dict[str, Any]:
        inelastic_drift_delta_in = (deflection_amplification_cd * elastic_drift_delta_e_in) / importance_factor_ie
        drift_ratio = inelastic_drift_delta_in / story_height_hsx_in
        allowable_ratio = 0.020 if risk_category in ("I", "II") else (0.015 if risk_category == "III" else 0.010)
        allowable_drift_in = allowable_ratio * story_height_hsx_in
        dcr = inelastic_drift_delta_in / allowable_drift_in
        is_pass = dcr <= 1.0
        return {
            "inelastic_story_drift_in": round(inelastic_drift_delta_in, 3),
            "story_drift_ratio": round(drift_ratio, 4),
            "allowable_drift_in": round(allowable_drift_in, 3),
            "drift_demand_capacity_ratio": round(dcr, 3),
            "status": "PASS" if is_pass else "FAIL",
            "is_acceptable": is_pass,
        }


class SuperHealthcareCleanroomKernel:
    """Stage-2 Hidden Domains: Semiconductor Fab Cleanroom (ISO 14644), Hospital (ASHRAE 170/NFPA 99) & School (IBC)."""

    @staticmethod
    def cleanroom_hospital_pressurization_and_ach(
        room_area_sqft: float,
        ceiling_height_ft: float,
        required_total_ach: float,
        required_oa_ach: float,
        target_delta_p_pa: float,
        leakage_area_sqft: float = 0.25,
        orifice_cd: float = 0.65,
    ) -> Dict[str, Any]:
        """ISO 14644-1 / ASHRAE 170 Room ACH & Orifice Differential Pressure Airflow Offset.

        Positive `target_delta_p_pa` (e.g. +15 Pa Fab / +2.5 Pa OR/PE) requires Supply > Return + Exhaust.
        Negative `target_delta_p_pa` (e.g. -2.5 Pa Hospital AII Isolation) requires Return + Exhaust > Supply.
        """
        vol_ft3 = room_area_sqft * ceiling_height_ft
        supply_from_ach_cfm = (vol_ft3 * required_total_ach) / 60.0
        min_outdoor_air_cfm = (vol_ft3 * required_oa_ach) / 60.0
        dp_in_wg = abs(target_delta_p_pa) / 249.089
        offset_cfm = 4005.0 * orifice_cd * leakage_area_sqft * math.sqrt(dp_in_wg)

        if target_delta_p_pa >= 0:
            supply_cfm = max(supply_from_ach_cfm, offset_cfm + 50.0)
            return_exhaust_cfm = supply_cfm - offset_cfm
            regime = "Positive Pressurization"
        else:
            return_exhaust_cfm = max(supply_from_ach_cfm, offset_cfm + 50.0)
            supply_cfm = return_exhaust_cfm - offset_cfm
            regime = "Negative Containment"

        return {
            "room_volume_ft3": round(vol_ft3, 1),
            "regime": regime,
            "pressure_offset_cfm": round(offset_cfm, 1),
            "required_supply_cfm": round(supply_cfm, 1),
            "required_return_plus_exhaust_cfm": round(return_exhaust_cfm, 1),
            "min_outdoor_air_cfm": round(min_outdoor_air_cfm, 1),
            "meets_ashrae170_2_5pa_min": abs(target_delta_p_pa) >= 2.5 - 1e-6,
        }

    @staticmethod
    def school_egress_and_risk_category(
        classroom_area_sqft: float,
        gym_assembly_area_sqft: float = 0.0,
        sprinklered: bool = True,
    ) -> Dict[str, Any]:
        """IBC Table 1004.5 Educational Occupant Load, Section 1005.3 Egress Width & ASCE 7 Risk Cat III."""
        occ_class = math.ceil(classroom_area_sqft / 20.0)
        occ_gym = math.ceil(gym_assembly_area_sqft / 15.0) if gym_assembly_area_sqft > 0 else 0
        total_occ = occ_class + occ_gym
        stair_factor = 0.20 if sprinklered else 0.30
        door_factor = 0.15 if sprinklered else 0.20
        risk_cat = "III" if total_occ > 250 else "II"
        ie_seismic = 1.25 if risk_cat == "III" else 1.00
        return {
            "total_occupants": total_occ,
            "asce7_risk_category": risk_cat,
            "seismic_importance_ie": ie_seismic,
            "min_stair_egress_width_in": round(max(44.0, total_occ * stair_factor), 1),
            "min_door_clear_width_in": round(max(32.0, total_occ * door_factor), 1),
        }


class ZeroTrustVerificationKernel:
    """Independent Physics Conservation, Equilibrium & Perturbation Sensitivity Auditor."""

    @staticmethod
    def verify_static_equilibrium(
        forces_xyz: Sequence[Tuple[float, float, float]],
        moments_xyz: Sequence[Tuple[float, float, float]] = (),
        tol: float = 1e-2,
    ) -> Dict[str, Any]:
        """Checks 3D static equilibrium: Sum(Fx)=0, Sum(Fy)=0, Sum(Fz)=0, Sum(Mx,My,Mz)=0."""
        rx = sum(f[0] for f in forces_xyz)
        ry = sum(f[1] for f in forces_xyz)
        rz = sum(f[2] for f in forces_xyz)
        mx = sum(m[0] for m in moments_xyz)
        my = sum(m[1] for m in moments_xyz)
        mz = sum(m[2] for m in moments_xyz)
        max_res = max(abs(rx), abs(ry), abs(rz), abs(mx), abs(my), abs(mz))
        return {
            "residual_forces": (round(rx, 5), round(ry, 5), round(rz, 5)),
            "residual_moments": (round(mx, 5), round(my, 5), round(mz, 5)),
            "in_equilibrium": max_res <= tol,
        }

    @staticmethod
    def verify_flow_or_kirchhoff_node(
        inflows: Sequence[float],
        outflows: Sequence[float],
        rel_tol: float = 1e-3,
    ) -> Dict[str, Any]:
        """Verifies KCL / Mass / Hydraulic Continuity: Sum(inflows) == Sum(outflows)."""
        s_in = sum(inflows)
        s_out = sum(outflows)
        scale = max(1.0, abs(s_in), abs(s_out))
        rel_err = abs(s_in - s_out) / scale
        return {
            "sum_in": round(s_in, 5),
            "sum_out": round(s_out, 5),
            "relative_imbalance": round(rel_err, 6),
            "is_conserved": rel_err <= rel_tol,
        }

    @staticmethod
    def perturbation_monotonicity_audit(
        fn: Callable[[float], float],
        base_x: float,
        expected_direction: str = "increasing",
        delta_frac: float = 0.05,
    ) -> Dict[str, Any]:
        """Perturbs input by +-5% to verify output is finite, non-constant, and physically monotonic."""
        if base_x == 0:
            dx = delta_frac
        else:
            dx = abs(base_x) * delta_frac
        y_low = float(fn(base_x - dx))
        y_mid = float(fn(base_x))
        y_high = float(fn(base_x + dx))
        finite = all(math.isfinite(v) for v in (y_low, y_mid, y_high))
        if expected_direction.lower().startswith("inc"):
            monotonic = (y_low < y_mid < y_high)
        else:
            monotonic = (y_low > y_mid > y_high)
        return {
            "y_minus_5pct": round(y_low, 6),
            "y_nominal": round(y_mid, 6),
            "y_plus_5pct": round(y_high, 6),
            "passes_sensitivity": finite and monotonic,
        }

    @staticmethod
    def solve_linear_system(
        matrix_a: Sequence[Sequence[float]],
        rhs_b: Sequence[float],
    ) -> List[float]:
        """Pure-Python Partial-Pivoting Gaussian Elimination for [A]{x} = {b}."""
        n = len(rhs_b)
        if n == 0 or len(matrix_a) != n or any(len(row) != n for row in matrix_a):
            raise ValueError("matrix_a must be non-empty square N x N matching rhs_b")
        aug = [list(map(float, matrix_a[i])) + [float(rhs_b[i])] for i in range(n)]
        for col in range(n):
            piv = max(range(col, n), key=lambda r: abs(aug[r][col]))
            if abs(aug[piv][col]) < 1e-14:
                raise ValueError("Singular or near-singular linear system")
            if piv != col:
                aug[col], aug[piv] = aug[piv], aug[col]
            div = aug[col][col]
            for r in range(col + 1, n):
                factor = aug[r][col] / div
                if factor != 0.0:
                    for c in range(col, n + 1):
                        aug[r][c] -= factor * aug[col][c]
        x = [0.0] * n
        for i in range(n - 1, -1, -1):
            s = aug[i][n] - sum(aug[i][j] * x[j] for j in range(i + 1, n))
            x[i] = s / aug[i][i]
        return x


class UnitCanonicalizer:
    """Deterministic SI <-> US Customary Engineering Unit Converter."""

    TO_SI_FACTORS: Dict[str, Tuple[float, str]] = {
        # Length -> m
        "m": (1.0, "m"),
        "mm": (1e-3, "m"),
        "cm": (1e-2, "m"),
        "km": (1e3, "m"),
        "in": (0.0254, "m"),
        "ft": (0.3048, "m"),
        "yd": (0.9144, "m"),
        # Area -> m2
        "m2": (1.0, "m2"),
        "in2": (6.4516e-4, "m2"),
        "ft2": (0.09290304, "m2"),
        "sqft": (0.09290304, "m2"),
        # Force -> N
        "n": (1.0, "N"),
        "kn": (1e3, "N"),
        "mn": (1e6, "N"),
        "lbf": (4.4482216, "N"),
        "kip": (4448.2216, "N"),
        "kips": (4448.2216, "N"),
        # Moment -> N*m
        "n-m": (1.0, "N*m"),
        "kn-m": (1e3, "N*m"),
        "lbf-ft": (1.3558179, "N*m"),
        "kip-ft": (1355.8179, "N*m"),
        "kip-in": (112.98483, "N*m"),
        # Pressure / Stress -> Pa
        "pa": (1.0, "Pa"),
        "kpa": (1e3, "Pa"),
        "mpa": (1e6, "Pa"),
        "gpa": (1e9, "Pa"),
        "psi": (6894.7573, "Pa"),
        "ksi": (6_894_757.3, "Pa"),
        "psf": (47.880259, "Pa"),
        "ksf": (47_880.259, "Pa"),
        "in.wg": (249.0889, "Pa"),
        "inwg": (249.0889, "Pa"),
        # Flow -> m3/s
        "m3/s": (1.0, "m3/s"),
        "l/s": (1e-3, "m3/s"),
        "gpm": (6.3090196e-5, "m3/s"),
        "cfs": (0.028316847, "m3/s"),
        "cfm": (4.7194745e-4, "m3/s"),
        # Power -> W
        "w": (1.0, "W"),
        "kw": (1e3, "W"),
        "mw": (1e6, "W"),
        "btu/hr": (0.29307107, "W"),
        "ton_ref": (3516.8528, "W"),
        "hp": (745.69987, "W"),
    }

    @classmethod
    def convert(cls, value: float, from_unit: str, to_unit: str) -> float:
        """Converts `value` between compatible engineering units (or C/F/K temperatures)."""
        fu = from_unit.strip().lower().replace(" ", "")
        tu = to_unit.strip().lower().replace(" ", "")
        if fu == tu:
            return float(value)
        if fu in ("c", "°c", "f", "°f", "k") and tu in ("c", "°c", "f", "°f", "k"):
            fc = fu.lstrip("°")
            tc = tu.lstrip("°")
            kelvin = (value + 273.15) if fc == "c" else (((value - 32.0) * 5.0 / 9.0 + 273.15) if fc == "f" else value)
            return (kelvin - 273.15) if tc == "c" else (((kelvin - 273.15) * 9.0 / 5.0 + 32.0) if tc == "f" else kelvin)
        if fu not in cls.TO_SI_FACTORS or tu not in cls.TO_SI_FACTORS:
            raise ValueError(f"Unsupported unit conversion: {from_unit!r} -> {to_unit!r}")
        f_scale, f_dim = cls.TO_SI_FACTORS[fu]
        t_scale, t_dim = cls.TO_SI_FACTORS[tu]
        if f_dim != t_dim:
            raise ValueError(f"Dimensional mismatch: {from_unit} ({f_dim}) != {to_unit} ({t_dim})")
        return (value * f_scale) / t_scale


class SuperScaffoldingTemporaryWorksKernel:
    """3D Scaffolding & Temporary Works Design per BS EN 12811-1:2003, EN 1993-1-1, EN 74-1 & Thai Ministerial Reg 2564."""

    TUBE_CATALOG: Dict[str, Dict[str, float]] = {
        "type3_s355_3.2mm": {
            "D_mm": 48.3,
            "t_mm": 3.2,
            "d_mm": 41.9,
            "fy_mpa": 355.0,
            "E_mpa": 210000.0,
            "A_cm2": 4.534,
            "I_cm4": 11.586,
            "r_cm": 1.599,
            "Wel_cm3": 4.797,
            "Wpl_cm3": 6.520,
            "Av_cm2": 2.886,
            "Npl_d_kn": 146.32,
            "Mpl_d_knm": 2.104,
            "Vpl_d_kn": 53.78,
            "buckling_alpha": 0.49,
        },
        "type4_s235_4.0mm": {
            "D_mm": 48.3,
            "t_mm": 4.0,
            "d_mm": 40.3,
            "fy_mpa": 235.0,
            "E_mpa": 210000.0,
            "A_cm2": 5.567,
            "I_cm4": 13.768,
            "r_cm": 1.573,
            "Wel_cm3": 5.701,
            "Wpl_cm3": 7.871,
            "Av_cm2": 3.544,
            "Npl_d_kn": 118.93,
            "Mpl_d_knm": 1.682,
            "Vpl_d_kn": 43.72,
            "buckling_alpha": 0.21,
        },
    }

    @classmethod
    def check_tubular_member_uls(
        cls,
        nd_kn: float,
        md_knm: float,
        vd_kn: float = 0.0,
        l_cr_m: float = 2.0,
        tube_type: str = "type3_s355_3.2mm",
        c_phi_knm_per_rad: float = 15.0,
    ) -> Dict[str, Any]:
        """BS EN 12811-1 Cl. 10.3.3.2 Eq. 9 Tubular Cosine Plastic Interaction + EN 1993-1-1 Buckling."""
        prop = cls.TUBE_CATALOG.get(tube_type, cls.TUBE_CATALOG["type3_s355_3.2mm"])
        n_pl_d = prop["Npl_d_kn"]
        m_pl_d = prop["Mpl_d_knm"]
        v_pl_d = prop["Vpl_d_kn"]

        v_ratio = abs(vd_kn) / v_pl_d
        if v_ratio > (1.0 / 3.0):
            rho_v = min(0.99, (2.0 * v_ratio - 1.0) ** 2)
            m_pl_v_d = m_pl_d * (1.0 - rho_v)
        else:
            m_pl_v_d = m_pl_d

        n_ratio = min(0.999, abs(nd_kn) / n_pl_d)
        m_cap_plastic = max(1e-6, m_pl_v_d * math.cos(0.5 * math.pi * n_ratio))
        uc_cross_section = abs(md_knm) / m_cap_plastic

        e_kn_cm2 = prop["E_mpa"] * 0.1
        i_cm4 = prop["I_cm4"]
        l_cr_cm = max(10.0, l_cr_m * 100.0)
        n_cr_kn = (math.pi ** 2) * e_kn_cm2 * i_cm4 / (l_cr_cm ** 2)
        n_rk_kn = prop["A_cm2"] * prop["fy_mpa"] * 0.1
        lam_bar = math.sqrt(n_rk_kn / n_cr_kn)
        alpha = prop["buckling_alpha"]
        phi = 0.5 * (1.0 + alpha * (lam_bar - 0.2) + (lam_bar ** 2))
        chi = min(1.0, 1.0 / (phi + math.sqrt(max(0.0, (phi ** 2) - (lam_bar ** 2)))))

        n_b_rd = chi * n_pl_d
        k_yy = min(1.5, 1.0 + 0.6 * lam_bar * (abs(nd_kn) / max(1e-6, n_b_rd)))
        uc_buckling = (abs(nd_kn) / max(1e-6, n_b_rd)) + k_yy * (abs(md_knm) / max(1e-6, m_pl_v_d))

        ei_knm2 = (prop["E_mpa"] * 1e3) * (prop["I_cm4"] * 1e-8)
        gamma_fixity = 1.0 / (1.0 + (3.0 * ei_knm2) / (max(1e-6, c_phi_knm_per_rad) * max(0.1, l_cr_m)))
        governing_uc = max(uc_cross_section, uc_buckling, n_ratio, v_ratio)
        return {
            "tube_type": tube_type,
            "n_cr_euler_kn": round(n_cr_kn, 2),
            "slenderness_lambda_bar": round(lam_bar, 4),
            "buckling_reduction_chi": round(chi, 4),
            "n_b_rd_kn": round(n_b_rd, 2),
            "m_plastic_reduced_knm": round(m_cap_plastic, 3),
            "monforton_wu_fixity_gamma": round(gamma_fixity, 4),
            "uc_cross_section_eq9": round(uc_cross_section, 4),
            "uc_member_buckling_ec3": round(uc_buckling, 4),
            "governing_uc": round(governing_uc, 4),
            "is_acceptable": governing_uc <= 1.0,
        }

    @staticmethod
    def global_sway_imperfection_and_coupler_check(
        n_columns_in_row: int,
        total_vertical_factored_load_kn: float,
        coupler_slip_force_fs1_kn: float,
        coupler_slip_force_fs2_kn: float = 0.0,
        coupler_pull_apart_fp_kn: float = 0.0,
        coupler_moment_mb_knm: float = 0.0,
        coupler_class: str = "B",
        spigot_overlap_mm: float = 150.0,
    ) -> Dict[str, Any]:
        """BS EN 12811-1 Cl. 10.2.2 Global Sway tan(psi_h) & Annex C EN 74-1 Coupler Interaction."""
        tan_psi = 0.010 if spigot_overlap_mm >= 150.0 else 0.015
        nr = max(1, n_columns_in_row)
        tan_psi_h = tan_psi * math.sqrt(0.5 * (1.0 + 1.0 / nr))
        h_imp_kn = total_vertical_factored_load_kn * tan_psi_h

        cls_u = coupler_class.strip().upper()
        fs_k = 15.0 if cls_u == "B" else 10.0
        fp_k = 30.0 if cls_u == "B" else 20.0
        mb_k = 0.80 if cls_u == "B" else 0.40
        gamma_m = 1.10
        fs_d = fs_k / gamma_m
        fp_d = fp_k / gamma_m
        mb_d = mb_k / gamma_m

        uc_slip_moment = (abs(coupler_slip_force_fs1_kn) / (2.0 * fs_d)) + (abs(coupler_slip_force_fs2_kn) / fs_d) + (abs(coupler_moment_mb_knm) / mb_d)
        uc_slip_pull = ((abs(coupler_slip_force_fs2_kn) / fs_d) ** 2) + ((abs(coupler_pull_apart_fp_kn) / fp_d) ** 2)
        uc_primary_slip = abs(coupler_slip_force_fs1_kn) / fs_d
        gov_coupler_uc = max(uc_slip_moment, uc_slip_pull, uc_primary_slip)

        return {
            "tan_psi_h": round(tan_psi_h, 5),
            "notional_imperfection_horizontal_kn": round(h_imp_kn, 3),
            "coupler_design_slip_fs_d_kn": round(fs_d, 2),
            "coupler_design_pull_fp_d_kn": round(fp_d, 2),
            "coupler_governing_uc": round(gov_coupler_uc, 4),
            "is_coupler_acceptable": gov_coupler_uc <= 1.0,
        }


class SuperBridgePrestressedKernel:
    """Bridge & Prestressed Concrete Engineering per AASHTO LRFD 9th Ed. & PCI Design Handbook."""

    @staticmethod
    def prestressed_girder_stresses_and_losses(
        area_in2: float,
        section_modulus_top_in3: float,
        section_modulus_bot_in3: float,
        initial_jacking_force_pi_kips: float,
        eccentricity_e_in: float,
        service_moment_dead_kip_ft: float,
        service_moment_live_kip_ft: float,
        fc_prime_psi: float = 6000.0,
        long_term_loss_fraction: float = 0.18,
    ) -> Dict[str, Any]:
        """Computes Service III extreme fiber stresses and Magnel limits."""
        pe_kips = initial_jacking_force_pi_kips * (1.0 - long_term_loss_fraction)
        m_total_in_kips = (service_moment_dead_kip_ft + service_moment_live_kip_ft) * 12.0
        f_bot_ksi = (pe_kips / area_in2) + (pe_kips * eccentricity_e_in / section_modulus_bot_in3) - (m_total_in_kips / section_modulus_bot_in3)
        f_top_ksi = (pe_kips / area_in2) - (pe_kips * eccentricity_e_in / section_modulus_top_in3) + (m_total_in_kips / section_modulus_top_in3)

        allow_comp_ksi = 0.60 * (fc_prime_psi / 1000.0)
        allow_tens_ksi = -0.19 * math.sqrt(fc_prime_psi / 1000.0)

        return {
            "effective_prestress_pe_kips": round(pe_kips, 2),
            "top_fiber_stress_ksi": round(f_top_ksi, 3),
            "bottom_fiber_stress_ksi": round(f_bot_ksi, 3),
            "allowable_compression_ksi": round(allow_comp_ksi, 3),
            "allowable_tension_ksi": round(allow_tens_ksi, 3),
            "passes_compression_limit": f_top_ksi <= allow_comp_ksi + 1e-6,
            "passes_tension_limit": f_bot_ksi >= allow_tens_ksi - 1e-6,
        }

    @staticmethod
    def aashto_elastomeric_bearing_pad(
        dead_plus_live_load_kips: float,
        length_l_in: float,
        width_w_in: float,
        internal_layer_thickness_hri_in: float,
        num_elastomer_layers: int,
        max_thermal_movement_delta_s_in: float,
        shear_modulus_g_ksi: float = 0.130,
    ) -> Dict[str, Any]:
        """AASHTO LRFD Section 14.7.6 Method A Elastomeric Bearing Pad Shape Factor & Shear Strain Check."""
        area_in2 = length_l_in * width_w_in
        shape_factor_s = (length_l_in * width_w_in) / (2.0 * internal_layer_thickness_hri_in * (length_l_in + width_w_in))
        total_hrt_in = internal_layer_thickness_hri_in * num_elastomer_layers
        sigma_s_ksi = dead_plus_live_load_kips / area_in2
        allow_sigma_ksi = min(1.25, 1.0 * shear_modulus_g_ksi * shape_factor_s)
        shear_strain_gamma = max_thermal_movement_delta_s_in / max(1e-6, total_hrt_in)

        return {
            "shape_factor_s": round(shape_factor_s, 3),
            "total_elastomer_thickness_hrt_in": round(total_hrt_in, 3),
            "average_compressive_stress_ksi": round(sigma_s_ksi, 3),
            "allowable_compressive_stress_ksi": round(allow_sigma_ksi, 3),
            "shear_strain_gamma_s": round(shear_strain_gamma, 4),
            "passes_shear_strain_0_50": shear_strain_gamma <= 0.50,
            "passes_compressive_stress": sigma_s_ksi <= allow_sigma_ksi + 1e-6,
        }


class SuperDeepExcavationSlopeKernel:
    """Deep Excavation Shoring, Basal Heave, Piping & Infinite Slope Stability (Peck 1969, CIRIA C760, Eurocode 7)."""

    @staticmethod
    def braced_excavation_basal_heave_and_peck_pressure(
        excavation_depth_h_m: float,
        excavation_width_b_m: float,
        soil_unit_weight_kn_m3: float,
        undrained_shear_strength_cu_kpa: float,
        surcharge_q_kpa: float = 10.0,
    ) -> Dict[str, Any]:
        """Terzaghi / Bjerrum-Eide Basal Heave Factor of Safety & Peck Apparent Earth Pressure."""
        stability_number_n = (soil_unit_weight_kn_m3 * excavation_depth_h_m + surcharge_q_kpa) / max(1e-3, undrained_shear_strength_cu_kpa)
        nc = min(9.0, 5.14 * (1.0 + 0.2 * (excavation_depth_h_m / max(1.0, excavation_width_b_m))))
        fs_heave = (nc * undrained_shear_strength_cu_kpa) / max(1e-3, soil_unit_weight_kn_m3 * excavation_depth_h_m + surcharge_q_kpa)

        if stability_number_n <= 4.0:
            ka_app = 0.30
        else:
            ka_app = max(0.25, 1.0 - (4.0 * undrained_shear_strength_cu_kpa) / (soil_unit_weight_kn_m3 * excavation_depth_h_m))
        p_apparent_kpa = ka_app * soil_unit_weight_kn_m3 * excavation_depth_h_m

        return {
            "stability_number_N": round(stability_number_n, 3),
            "bearing_factor_Nc": round(nc, 3),
            "basal_heave_fs": round(fs_heave, 3),
            "peck_apparent_pressure_kpa": round(p_apparent_kpa, 2),
            "passes_basal_heave_1_50": fs_heave >= 1.50,
        }

    @staticmethod
    def infinite_slope_effective_stress_stability(
        slope_angle_deg: float,
        failure_depth_z_m: float,
        effective_cohesion_c_kpa: float,
        effective_friction_phi_deg: float,
        soil_unit_weight_kn_m3: float,
        water_table_height_above_slip_hw_m: float = 0.0,
    ) -> Dict[str, Any]:
        """Effective Stress Infinite Slope Factor of Safety with Seepage Parallel to Slope."""
        beta = math.radians(slope_angle_deg)
        phi = math.radians(effective_friction_phi_deg)
        gamma_w = 9.81
        u_kpa = gamma_w * water_table_height_above_slip_hw_m * (math.cos(beta) ** 2)
        sigma_n = soil_unit_weight_kn_m3 * failure_depth_z_m * (math.cos(beta) ** 2)
        tau_d = soil_unit_weight_kn_m3 * failure_depth_z_m * math.sin(beta) * math.cos(beta)
        tau_r = effective_cohesion_c_kpa + max(0.0, sigma_n - u_kpa) * math.tan(phi)
        fs = tau_r / max(1e-6, tau_d)
        return {
            "pore_pressure_u_kpa": round(u_kpa, 2),
            "driving_shear_kpa": round(tau_d, 2),
            "resisting_shear_kpa": round(tau_r, 2),
            "factor_of_safety": round(fs, 3),
            "is_stable_fs_1_30": fs >= 1.30,
        }


class SuperWaterHammerEnvironmentalKernel:
    """Transient Water Hammer Surge (Joukowsky AWWA M11) & USBR Stilling Basin Design."""

    @staticmethod
    def joukowsky_water_hammer_surge(
        initial_velocity_m_s: float,
        pipe_diameter_mm: float,
        wall_thickness_mm: float,
        pipe_youngs_modulus_gpa: float = 200.0,
        fluid_bulk_modulus_gpa: float = 2.15,
        fluid_density_kg_m3: float = 1000.0,
        static_head_m: float = 50.0,
    ) -> Dict[str, Any]:
        """Computes elastic wave celerity `a` (m/s) and Joukowsky instantaneous surge head."""
        k_pa = fluid_bulk_modulus_gpa * 1e9
        e_pa = pipe_youngs_modulus_gpa * 1e9
        d_over_t = pipe_diameter_mm / max(0.5, wall_thickness_mm)
        wave_speed_a = math.sqrt((k_pa / fluid_density_kg_m3) / (1.0 + (k_pa / e_pa) * d_over_t))
        delta_h_m = (wave_speed_a * initial_velocity_m_s) / 9.80665
        delta_p_kpa = (fluid_density_kg_m3 * wave_speed_a * initial_velocity_m_s) / 1000.0
        max_total_head_m = static_head_m + delta_h_m
        return {
            "wave_celerity_a_m_s": round(wave_speed_a, 1),
            "joukowsky_surge_head_m": round(delta_h_m, 2),
            "joukowsky_surge_pressure_kpa": round(delta_p_kpa, 2),
            "max_transient_head_m": round(max_total_head_m, 2),
        }

    @staticmethod
    def usbr_hydraulic_jump_stilling_basin(
        unit_discharge_q_m2_s: float,
        pre_jump_depth_y1_m: float,
    ) -> Dict[str, Any]:
        """USBR Monograph 25 Conjugate Depth y2, Froude Number Fr1 & Energy Loss dE."""
        v1 = unit_discharge_q_m2_s / max(1e-4, pre_jump_depth_y1_m)
        fr1 = v1 / math.sqrt(9.80665 * max(1e-4, pre_jump_depth_y1_m))
        y2 = 0.5 * pre_jump_depth_y1_m * (math.sqrt(1.0 + 8.0 * (fr1 ** 2)) - 1.0)
        delta_e_m = ((y2 - pre_jump_depth_y1_m) ** 3) / (4.0 * pre_jump_depth_y1_m * y2)
        basin_type = "USBR Type III (Chute Blocks + Baffle Piers)" if 4.5 <= fr1 <= 17.0 else ("USBR Type IV" if 2.5 <= fr1 < 4.5 else "USBR Type II")
        return {
            "pre_jump_velocity_m_s": round(v1, 2),
            "froude_number_fr1": round(fr1, 3),
            "conjugate_sequant_depth_y2_m": round(y2, 3),
            "energy_head_loss_m": round(delta_e_m, 3),
            "recommended_usbr_basin": basin_type,
        }


class SuperSubstationProtectionHarmonicsKernel:
    """High-Voltage Relay Coordination (IEC 60255 IDMT) & Capacitor Harmonic Resonance (IEEE 519)."""

    IEC_CURVES: Dict[str, Tuple[float, float]] = {
        "standard_inverse": (0.14, 0.02),
        "very_inverse": (13.5, 1.0),
        "extremely_inverse": (80.0, 2.0),
        "long_time_inverse": (120.0, 1.0),
    }

    @classmethod
    def iec_idmt_relay_operating_time(
        cls,
        fault_current_a: float,
        pickup_current_ip_a: float,
        time_multiplier_tms: float = 0.10,
        curve_type: str = "standard_inverse",
    ) -> Dict[str, Any]:
        """IEC 60255 IDMT Overcurrent Relay Operating Time."""
        k, alpha = cls.IEC_CURVES.get(curve_type.lower().strip(), cls.IEC_CURVES["standard_inverse"])
        psm = fault_current_a / max(1e-3, pickup_current_ip_a)
        if psm <= 1.01:
            return {"plug_setting_multiplier": round(psm, 3), "trips": False, "operating_time_sec": float("inf")}
        t_sec = time_multiplier_tms * (k / ((psm ** alpha) - 1.0))
        return {
            "curve_type": curve_type,
            "plug_setting_multiplier": round(psm, 3),
            "trips": True,
            "operating_time_sec": round(t_sec, 4),
        }

    @staticmethod
    def capacitor_bank_harmonic_resonance(
        short_circuit_mva: float,
        capacitor_bank_mvar: float,
        fundamental_freq_hz: float = 50.0,
    ) -> Dict[str, Any]:
        """IEEE 519 Parallel Harmonic Resonance Order hr = sqrt(S_sc / Q_c)."""
        h_r = math.sqrt(short_circuit_mva / max(1e-4, capacitor_bank_mvar))
        f_r_hz = fundamental_freq_hz * h_r
        near_5th_or_7th = any(abs(h_r - h) <= 0.35 for h in (5.0, 7.0, 11.0, 13.0))
        return {
            "harmonic_resonance_order_hr": round(h_r, 3),
            "resonance_frequency_hz": round(f_r_hz, 1),
            "risk_of_5th_7th_amplification": near_5th_or_7th,
            "recommended_detuning_reactor_pct": 7.0 if near_5th_or_7th else 0.0,
        }


class SuperSemiconductorMedicalSteamKernel:
    """Semiconductor Fab Tool Vibration Isolation (VC-E) & Steam Condensate Flash Recovery."""

    VC_LIMITS_UM_S: Dict[str, float] = {
        "VC-A": 50.0, "VC-B": 25.0, "VC-C": 12.5, "VC-D": 6.25, "VC-E": 3.125,
    }

    @classmethod
    def vibration_isolation_transmissibility(
        cls,
        disturbing_freq_hz: float,
        isolator_natural_freq_fn_hz: float,
        damping_ratio_zeta: float = 0.05,
        input_floor_velocity_um_s: float = 25.0,
        target_vc_class: str = "VC-E",
    ) -> Dict[str, Any]:
        """Computes SDOF Vibration Transmissibility T and checks compliance against VC Criteria."""
        r = disturbing_freq_hz / max(1e-4, isolator_natural_freq_fn_hz)
        num = 1.0 + (2.0 * damping_ratio_zeta * r) ** 2
        den = ((1.0 - (r ** 2)) ** 2) + ((2.0 * damping_ratio_zeta * r) ** 2)
        transmissibility = math.sqrt(num / max(1e-12, den))
        transmitted_vel_um_s = input_floor_velocity_um_s * transmissibility
        limit_um_s = cls.VC_LIMITS_UM_S.get(target_vc_class.upper().strip(), 3.125)
        return {
            "frequency_ratio_r": round(r, 3),
            "transmissibility_T": round(transmissibility, 4),
            "isolation_efficiency_pct": round(max(0.0, (1.0 - transmissibility) * 100.0), 2),
            "transmitted_velocity_um_s": round(transmitted_vel_um_s, 3),
            "vc_limit_um_s": limit_um_s,
            "meets_vc_criterion": transmitted_vel_um_s <= limit_um_s,
        }

    @staticmethod
    def steam_condensate_flash_steam(
        condensate_mass_flow_kg_hr: float,
        high_pressure_sensible_hf1_kj_kg: float,
        low_pressure_sensible_hf2_kj_kg: float,
        low_pressure_latent_hfg2_kj_kg: float,
    ) -> Dict[str, Any]:
        """Thermodynamic Flash Steam Fraction x = (hf1 - hf2) / hfg2."""
        flash_fraction = max(0.0, (high_pressure_sensible_hf1_kj_kg - low_pressure_sensible_hf2_kj_kg) / max(1.0, low_pressure_latent_hfg2_kj_kg))
        flash_mass_kg_hr = condensate_mass_flow_kg_hr * flash_fraction
        return {
            "flash_steam_fraction": round(flash_fraction, 4),
            "flash_steam_pct": round(flash_fraction * 100.0, 2),
            "flash_steam_kg_hr": round(flash_mass_kg_hr, 2),
            "remaining_liquid_condensate_kg_hr": round(condensate_mass_flow_kg_hr - flash_mass_kg_hr, 2),
        }


class SuperReliabilityFireSteelAcousticsKernel:
    """IEC 61508 SIL Voting Reliability & Eurocode 3 Structural Fire Steel Reduction."""

    @staticmethod
    def sil_pfd_avg_voting_architecture(
        lambda_du_per_hour: float,
        proof_test_interval_ti_hours: float = 8760.0,
        common_cause_beta: float = 0.05,
        architecture: str = "1oo2",
    ) -> Dict[str, Any]:
        """IEC 61508 Simplified PFD_avg and SIL Classification (SIL 1..4)."""
        arch = architecture.lower().strip()
        lt = lambda_du_per_hour * proof_test_interval_ti_hours
        if arch == "1oo1":
            pfd = 0.5 * lt
        elif arch == "1oo2":
            pfd = (((1.0 - common_cause_beta) * lt) ** 2) / 3.0 + 0.5 * common_cause_beta * lt
        elif arch == "2oo3":
            pfd = ((1.0 - common_cause_beta) * lt) ** 2 + 0.5 * common_cause_beta * lt
        else:
            raise ValueError(f"Unsupported SIS voting architecture: {architecture}")

        rrf = 1.0 / max(1e-12, pfd)
        if 1e-5 <= pfd < 1e-4:
            sil = 4
        elif 1e-4 <= pfd < 1e-3:
            sil = 3
        elif 1e-3 <= pfd < 1e-2:
            sil = 2
        elif 1e-2 <= pfd < 1e-1:
            sil = 1
        else:
            sil = 0
        return {
            "architecture": arch,
            "pfd_avg": round(pfd, 7),
            "risk_reduction_factor_rrf": round(rrf, 1),
            "achieved_sil": sil,
        }

    @staticmethod
    def eurocode3_steel_fire_reduction(steel_temp_c: float) -> Dict[str, Any]:
        """EN 1993-1-2 Table 3.1 Structural Steel Yield Strength & Modulus Reduction at High Temp."""
        table = [
            (20.0, 1.000, 1.000), (100.0, 1.000, 1.000), (200.0, 1.000, 0.900),
            (300.0, 1.000, 0.800), (400.0, 1.000, 0.700), (500.0, 0.780, 0.600),
            (600.0, 0.470, 0.310), (700.0, 0.230, 0.130), (800.0, 0.110, 0.090),
            (900.0, 0.060, 0.0675), (1000.0, 0.040, 0.045),
        ]
        t = max(20.0, min(1000.0, float(steel_temp_c)))
        ky, ke = 0.04, 0.045
        for i in range(len(table) - 1):
            t0, ky0, ke0 = table[i]
            t1, ky1, ke1 = table[i + 1]
            if t0 <= t <= t1:
                frac = (t - t0) / (t1 - t0)
                ky = ky0 + frac * (ky1 - ky0)
                ke = ke0 + frac * (ke1 - ke0)
                break
        return {
            "steel_temp_c": round(t, 1),
            "k_y_theta_yield_factor": round(ky, 4),
            "k_E_theta_modulus_factor": round(ke, 4),
        }



class SuperScaffoldingTemporaryWorksKernel:
    """3D Scaffolding & Temporary Works Design per BS EN 12811-1:2003, EN 1993-1-1, EN 74-1 & Thai Ministerial Reg 2564."""

    TUBE_CATALOG: Dict[str, Dict[str, float]] = {
        "type3_s355_3.2mm": {
            "D_mm": 48.3,
            "t_mm": 3.2,
            "d_mm": 41.9,
            "fy_mpa": 355.0,
            "E_mpa": 210000.0,
            "A_cm2": 4.534,
            "I_cm4": 11.586,
            "r_cm": 1.599,
            "Wel_cm3": 4.797,
            "Wpl_cm3": 6.520,
            "Av_cm2": 2.886,
            "Npl_d_kn": 146.32,
            "Mpl_d_knm": 2.104,
            "Vpl_d_kn": 53.78,
            "buckling_alpha": 0.49,  # Curve c (cold-formed EN 10219)
        },
        "type4_s235_4.0mm": {
            "D_mm": 48.3,
            "t_mm": 4.0,
            "d_mm": 40.3,
            "fy_mpa": 235.0,
            "E_mpa": 210000.0,
            "A_cm2": 5.567,
            "I_cm4": 13.768,
            "r_cm": 1.573,
            "Wel_cm3": 5.701,
            "Wpl_cm3": 7.871,
            "Av_cm2": 3.544,
            "Npl_d_kn": 118.93,
            "Mpl_d_knm": 1.682,
            "Vpl_d_kn": 43.72,
            "buckling_alpha": 0.21,  # Curve a (hot-finished EN 39)
        },
    }

    LOAD_CLASSES: Dict[int, Dict[str, float]] = {
        1: {"q1_kpa": 0.75, "F1_kn": 1.50, "F2_kn": 1.00, "q2_kpa": 0.0, "ap": 0.0},
        2: {"q1_kpa": 1.50, "F1_kn": 1.50, "F2_kn": 1.00, "q2_kpa": 0.0, "ap": 0.0},
        3: {"q1_kpa": 2.00, "F1_kn": 1.50, "F2_kn": 1.00, "q2_kpa": 0.0, "ap": 0.0},
        4: {"q1_kpa": 3.00, "F1_kn": 3.00, "F2_kn": 1.00, "q2_kpa": 5.00, "ap": 0.40},
        5: {"q1_kpa": 4.50, "F1_kn": 3.00, "F2_kn": 1.00, "q2_kpa": 7.50, "ap": 0.40},
        6: {"q1_kpa": 6.00, "F1_kn": 3.00, "F2_kn": 1.00, "q2_kpa": 10.00, "ap": 0.50},
    }

    @classmethod
    def check_tubular_member_uls(
        cls,
        nd_kn: float,
        md_knm: float,
        vd_kn: float = 0.0,
        l_cr_m: float = 2.0,
        tube_type: str = "type3_s355_3.2mm",
        c_phi_knm_per_rad: float = 15.0,
    ) -> Dict[str, Any]:
        """BS EN 12811-1 Cl. 10.3.3.2 Eq. 9 Tubular Cosine Plastic Interaction + EN 1993-1-1 Buckling."""
        prop = cls.TUBE_CATALOG.get(tube_type, cls.TUBE_CATALOG["type3_s355_3.2mm"])
        n_pl_d = prop["Npl_d_kn"]
        m_pl_d = prop["Mpl_d_knm"]
        v_pl_d = prop["Vpl_d_kn"]

        # Shear reduction per EN 1993-1-1 Cl. 6.2.8 if Vd > Vpl,d / 3
        v_ratio = abs(vd_kn) / v_pl_d
        if v_ratio > (1.0 / 3.0):
            rho_v = min(0.99, (2.0 * v_ratio - 1.0) ** 2)
            m_pl_v_d = m_pl_d * (1.0 - rho_v)
        else:
            m_pl_v_d = m_pl_d

        n_ratio = min(0.999, abs(nd_kn) / n_pl_d)
        m_cap_plastic = max(1e-6, m_pl_v_d * math.cos(0.5 * math.pi * n_ratio))
        uc_cross_section = abs(md_knm) / m_cap_plastic

        # EC3 Flexural Buckling
        e_kn_cm2 = prop["E_mpa"] * 0.1
        i_cm4 = prop["I_cm4"]
        l_cr_cm = max(10.0, l_cr_m * 100.0)
        n_cr_kn = (math.pi ** 2) * e_kn_cm2 * i_cm4 / (l_cr_cm ** 2)
        n_rk_kn = prop["A_cm2"] * prop["fy_mpa"] * 0.1
        lam_bar = math.sqrt(n_rk_kn / n_cr_kn)
        alpha = prop["buckling_alpha"]
        phi = 0.5 * (1.0 + alpha * (lam_bar - 0.2) + (lam_bar ** 2))
        chi = min(1.0, 1.0 / (phi + math.sqrt(max(0.0, (phi ** 2) - (lam_bar ** 2)))))

        n_b_rd = chi * n_pl_d
        k_yy = min(1.5, 1.0 + 0.6 * lam_bar * (abs(nd_kn) / max(1e-6, n_b_rd)))
        uc_buckling = (abs(nd_kn) / max(1e-6, n_b_rd)) + k_yy * (abs(md_knm) / max(1e-6, m_pl_v_d))

        # Monforton-Wu semi-rigid fixity factor gamma = 1 / (1 + 3EI / (c_phi * L))
        ei_knm2 = (prop["E_mpa"] * 1e3) * (prop["I_cm4"] * 1e-8)
        gamma_fixity = 1.0 / (1.0 + (3.0 * ei_knm2) / (max(1e-6, c_phi_knm_per_rad) * max(0.1, l_cr_m)))

        governing_uc = max(uc_cross_section, uc_buckling, n_ratio, v_ratio)
        return {
            "tube_type": tube_type,
            "n_cr_euler_kn": round(n_cr_kn, 2),
            "slenderness_lambda_bar": round(lam_bar, 4),
            "buckling_reduction_chi": round(chi, 4),
            "n_b_rd_kn": round(n_b_rd, 2),
            "m_plastic_reduced_knm": round(m_cap_plastic, 3),
            "monforton_wu_fixity_gamma": round(gamma_fixity, 4),
            "uc_cross_section_eq9": round(uc_cross_section, 4),
            "uc_member_buckling_ec3": round(uc_buckling, 4),
            "governing_uc": round(governing_uc, 4),
            "is_acceptable": governing_uc <= 1.0,
        }

    @staticmethod
    def global_sway_imperfection_and_coupler_check(
        n_columns_in_row: int,
        total_vertical_factored_load_kn: float,
        coupler_slip_force_fs1_kn: float,
        coupler_slip_force_fs2_kn: float = 0.0,
        coupler_pull_apart_fp_kn: float = 0.0,
        coupler_moment_mb_knm: float = 0.0,
        coupler_class: str = "B",
        spigot_overlap_mm: float = 150.0,
    ) -> Dict[str, Any]:
        """BS EN 12811-1 Cl. 10.2.2 Global Sway tan(psi_h) & Annex C EN 74-1 Coupler Interaction."""
        tan_psi = 0.010 if spigot_overlap_mm >= 150.0 else 0.015
        nr = max(1, n_columns_in_row)
        tan_psi_h = tan_psi * math.sqrt(0.5 * (1.0 + 1.0 / nr))
        h_imp_kn = total_vertical_factored_load_kn * tan_psi_h

        cls_u = coupler_class.strip().upper()
        fs_k = 15.0 if cls_u == "B" else 10.0
        fp_k = 30.0 if cls_u == "B" else 20.0
        mb_k = 0.80 if cls_u == "B" else 0.40
        gamma_m = 1.10
        fs_d = fs_k / gamma_m
        fp_d = fp_k / gamma_m
        mb_d = mb_k / gamma_m

        uc_slip_moment = (abs(coupler_slip_force_fs1_kn) / (2.0 * fs_d)) + (abs(coupler_slip_force_fs2_kn) / fs_d) + (abs(coupler_moment_mb_knm) / mb_d)
        uc_slip_pull = ((abs(coupler_slip_force_fs2_kn) / fs_d) ** 2) + ((abs(coupler_pull_apart_fp_kn) / fp_d) ** 2)
        uc_primary_slip = abs(coupler_slip_force_fs1_kn) / fs_d
        gov_coupler_uc = max(uc_slip_moment, uc_slip_pull, uc_primary_slip)

        return {
            "tan_psi_h": round(tan_psi_h, 5),
            "notional_imperfection_horizontal_kn": round(h_imp_kn, 3),
            "coupler_design_slip_fs_d_kn": round(fs_d, 2),
            "coupler_design_pull_fp_d_kn": round(fp_d, 2),
            "coupler_governing_uc": round(gov_coupler_uc, 4),
            "is_coupler_acceptable": gov_coupler_uc <= 1.0,
        }


class SuperBridgePrestressedKernel:
    """Bridge & Prestressed Concrete Engineering per AASHTO LRFD 9th Ed. & PCI Design Handbook."""

    @staticmethod
    def prestressed_girder_stresses_and_losses(
        area_in2: float,
        section_modulus_top_in3: float,
        section_modulus_bot_in3: float,
        initial_jacking_force_pi_kips: float,
        eccentricity_e_in: float,
        service_moment_dead_kip_ft: float,
        service_moment_live_kip_ft: float,
        fc_prime_psi: float = 6000.0,
        long_term_loss_fraction: float = 0.18,
    ) -> Dict[str, Any]:
        """Computes Service III extreme fiber stresses (compression positive, tension negative) and Magnel feasibility."""
        pe_kips = initial_jacking_force_pi_kips * (1.0 - long_term_loss_fraction)
        m_total_in_kips = (service_moment_dead_kip_ft + service_moment_live_kip_ft) * 12.0

        # Bottom fiber stress under effective prestress + full service load
        f_bot_ksi = (pe_kips / area_in2) + (pe_kips * eccentricity_e_in / section_modulus_bot_in3) - (m_total_in_kips / section_modulus_bot_in3)
        # Top fiber stress under effective prestress + full service load
        f_top_ksi = (pe_kips / area_in2) - (pe_kips * eccentricity_e_in / section_modulus_top_in3) + (m_total_in_kips / section_modulus_top_in3)

        allow_comp_ksi = 0.60 * (fc_prime_psi / 1000.0)
        allow_tens_ksi = -0.19 * math.sqrt(fc_prime_psi / 1000.0)  # AASHTO Class U/T tension limit (ksi)

        return {
            "effective_prestress_pe_kips": round(pe_kips, 2),
            "top_fiber_stress_ksi": round(f_top_ksi, 3),
            "bottom_fiber_stress_ksi": round(f_bot_ksi, 3),
            "allowable_compression_ksi": round(allow_comp_ksi, 3),
            "allowable_tension_ksi": round(allow_tens_ksi, 3),
            "passes_compression_limit": f_top_ksi <= allow_comp_ksi + 1e-6,
            "passes_tension_limit": f_bot_ksi >= allow_tens_ksi - 1e-6,
        }

    @staticmethod
    def aashto_elastomeric_bearing_pad(
        dead_plus_live_load_kips: float,
        length_l_in: float,
        width_w_in: float,
        internal_layer_thickness_hri_in: float,
        num_elastomer_layers: int,
        max_thermal_movement_delta_s_in: float,
        shear_modulus_g_ksi: float = 0.130,
    ) -> Dict[str, Any]:
        """AASHTO LRFD Section 14.7.6 Method A Elastomeric Bearing Pad Shape Factor & Shear Strain Check."""
        area_in2 = length_l_in * width_w_in
        shape_factor_s = (length_l_in * width_w_in) / (2.0 * internal_layer_thickness_hri_in * (length_l_in + width_w_in))
        total_hrt_in = internal_layer_thickness_hri_in * num_elastomer_layers
        sigma_s_ksi = dead_plus_live_load_kips / area_in2
        allow_sigma_ksi = min(1.25, 1.0 * shear_modulus_g_ksi * shape_factor_s)
        shear_strain_gamma = max_thermal_movement_delta_s_in / max(1e-6, total_hrt_in)

        return {
            "shape_factor_s": round(shape_factor_s, 3),
            "total_elastomer_thickness_hrt_in": round(total_hrt_in, 3),
            "average_compressive_stress_ksi": round(sigma_s_ksi, 3),
            "allowable_compressive_stress_ksi": round(allow_sigma_ksi, 3),
            "shear_strain_gamma_s": round(shear_strain_gamma, 4),
            "passes_shear_strain_0_50": shear_strain_gamma <= 0.50,
            "passes_compressive_stress": sigma_s_ksi <= allow_sigma_ksi + 1e-6,
        }


class SuperDeepExcavationSlopeKernel:
    """Deep Excavation Shoring, Basal Heave, Piping & Infinite Slope Stability (Peck 1969, CIRIA C760, Eurocode 7)."""

    @staticmethod
    def braced_excavation_basal_heave_and_peck_pressure(
        excavation_depth_h_m: float,
        excavation_width_b_m: float,
        soil_unit_weight_kn_m3: float,
        undrained_shear_strength_cu_kpa: float,
        surcharge_q_kpa: float = 10.0,
    ) -> Dict[str, Any]:
        """Terzaghi / Bjerrum-Eide Basal Heave Factor of Safety & Peck Apparent Earth Pressure."""
        stability_number_n = (soil_unit_weight_kn_m3 * excavation_depth_h_m + surcharge_q_kpa) / max(1e-3, undrained_shear_strength_cu_kpa)
        # Bjerrum-Eide Nc approximation for rectangular deep cut
        nc = min(9.0, 5.14 * (1.0 + 0.2 * (excavation_depth_h_m / max(1.0, excavation_width_b_m))))
        fs_heave = (nc * undrained_shear_strength_cu_kpa) / max(1e-3, soil_unit_weight_kn_m3 * excavation_depth_h_m + surcharge_q_kpa)

        if stability_number_n <= 4.0:
            ka_app = 0.30
        else:
            ka_app = max(0.25, 1.0 - (4.0 * undrained_shear_strength_cu_kpa) / (soil_unit_weight_kn_m3 * excavation_depth_h_m))
        p_apparent_kpa = ka_app * soil_unit_weight_kn_m3 * excavation_depth_h_m

        return {
            "stability_number_N": round(stability_number_n, 3),
            "bearing_factor_Nc": round(nc, 3),
            "basal_heave_fs": round(fs_heave, 3),
            "peck_apparent_pressure_kpa": round(p_apparent_kpa, 2),
            "passes_basal_heave_1_50": fs_heave >= 1.50,
        }

    @staticmethod
    def infinite_slope_effective_stress_stability(
        slope_angle_deg: float,
        failure_depth_z_m: float,
        effective_cohesion_c_kpa: float,
        effective_friction_phi_deg: float,
        soil_unit_weight_kn_m3: float,
        water_table_height_above_slip_hw_m: float = 0.0,
    ) -> Dict[str, Any]:
        """Effective Stress Infinite Slope Factor of Safety with Seepage Parallel to Slope."""
        beta = math.radians(slope_angle_deg)
        phi = math.radians(effective_friction_phi_deg)
        gamma_w = 9.81
        u_kpa = gamma_w * water_table_height_above_slip_hw_m * (math.cos(beta) ** 2)
        sigma_n = soil_unit_weight_kn_m3 * failure_depth_z_m * (math.cos(beta) ** 2)
        tau_d = soil_unit_weight_kn_m3 * failure_depth_z_m * math.sin(beta) * math.cos(beta)
        tau_r = effective_cohesion_c_kpa + max(0.0, sigma_n - u_kpa) * math.tan(phi)
        fs = tau_r / max(1e-6, tau_d)
        return {
            "pore_pressure_u_kpa": round(u_kpa, 2),
            "driving_shear_kpa": round(tau_d, 2),
            "resisting_shear_kpa": round(tau_r, 2),
            "factor_of_safety": round(fs, 3),
            "is_stable_fs_1_30": fs >= 1.30,
        }


class SuperWaterHammerEnvironmentalKernel:
    """Transient Water Hammer Surge (Joukowsky AWWA M11), USBR Stilling Basin & Wastewater Process Design."""

    @staticmethod
    def joukowsky_water_hammer_surge(
        initial_velocity_m_s: float,
        pipe_diameter_mm: float,
        wall_thickness_mm: float,
        pipe_youngs_modulus_gpa: float = 200.0,
        fluid_bulk_modulus_gpa: float = 2.15,
        fluid_density_kg_m3: float = 1000.0,
        static_head_m: float = 50.0,
    ) -> Dict[str, Any]:
        """Computes elastic wave speed celerity `a` (m/s) and Joukowsky instantaneous valve-closure pressure surge."""
        k_pa = fluid_bulk_modulus_gpa * 1e9
        e_pa = pipe_youngs_modulus_gpa * 1e9
        d_over_t = pipe_diameter_mm / max(0.5, wall_thickness_mm)
        wave_speed_a = math.sqrt((k_pa / fluid_density_kg_m3) / (1.0 + (k_pa / e_pa) * d_over_t))
        delta_h_m = (wave_speed_a * initial_velocity_m_s) / 9.80665
        delta_p_kpa = (fluid_density_kg_m3 * wave_speed_a * initial_velocity_m_s) / 1000.0
        max_total_head_m = static_head_m + delta_h_m
        return {
            "wave_celerity_a_m_s": round(wave_speed_a, 1),
            "joukowsky_surge_head_m": round(delta_h_m, 2),
            "joukowsky_surge_pressure_kpa": round(delta_p_kpa, 2),
            "max_transient_head_m": round(max_total_head_m, 2),
        }

    @staticmethod
    def usbr_hydraulic_jump_stilling_basin(
        unit_discharge_q_m2_s: float,
        pre_jump_depth_y1_m: float,
    ) -> Dict[str, Any]:
        """USBR Monograph 25 Belanger Conjugate Depth y2, Froude Number Fr1 & Energy Loss dE."""
        v1 = unit_discharge_q_m2_s / max(1e-4, pre_jump_depth_y1_m)
        fr1 = v1 / math.sqrt(9.80665 * max(1e-4, pre_jump_depth_y1_m))
        y2 = 0.5 * pre_jump_depth_y1_m * (math.sqrt(1.0 + 8.0 * (fr1 ** 2)) - 1.0)
        delta_e_m = ((y2 - pre_jump_depth_y1_m) ** 3) / (4.0 * pre_jump_depth_y1_m * y2)
        basin_type = "USBR Type III (Chute Blocks + Baffle Piers)" if 4.5 <= fr1 <= 17.0 else ("USBR Type IV" if 2.5 <= fr1 < 4.5 else "USBR Type II")
        return {
            "pre_jump_velocity_m_s": round(v1, 2),
            "froude_number_fr1": round(fr1, 3),
            "conjugate_sequant_depth_y2_m": round(y2, 3),
            "energy_head_loss_m": round(delta_e_m, 3),
            "recommended_usbr_basin": basin_type,
        }


class SuperSubstationProtectionHarmonicsKernel:
    """High-Voltage Relay Coordination (IEC 60255 IDMT), Capacitor Harmonic Resonance (IEEE 519) & Arc Flash (IEEE 1584)."""

    IEC_CURVES: Dict[str, Tuple[float, float]] = {
        "standard_inverse": (0.14, 0.02),
        "very_inverse": (13.5, 1.0),
        "extremely_inverse": (80.0, 2.0),
        "long_time_inverse": (120.0, 1.0),
    }

    @classmethod
    def iec_idmt_relay_operating_time(
        cls,
        fault_current_a: float,
        pickup_current_ip_a: float,
        time_multiplier_tms: float = 0.10,
        curve_type: str = "standard_inverse",
    ) -> Dict[str, Any]:
        """IEC 60255 IDMT Overcurrent Relay Operating Time t = TMS * k / ((I / Ip)^alpha - 1)."""
        k, alpha = cls.IEC_CURVES.get(curve_type.lower().strip(), cls.IEC_CURVES["standard_inverse"])
        psm = fault_current_a / max(1e-3, pickup_current_ip_a)
        if psm <= 1.01:
            return {"plug_setting_multiplier": round(psm, 3), "trips": False, "operating_time_sec": float("inf")}
        t_sec = time_multiplier_tms * (k / ((psm ** alpha) - 1.0))
        return {
            "curve_type": curve_type,
            "plug_setting_multiplier": round(psm, 3),
            "trips": True,
            "operating_time_sec": round(t_sec, 4),
        }

    @staticmethod
    def capacitor_bank_harmonic_resonance(
        short_circuit_mva: float,
        capacitor_bank_mvar: float,
        fundamental_freq_hz: float = 50.0,
    ) -> Dict[str, Any]:
        """IEEE 519 Parallel Harmonic Resonance Order h_r = sqrt(S_sc / Q_c) & Detuned Reactor Check."""
        h_r = math.sqrt(short_circuit_mva / max(1e-4, capacitor_bank_mvar))
        f_r_hz = fundamental_freq_hz * h_r
        near_5th_or_7th = any(abs(h_r - h) <= 0.35 for h in (5.0, 7.0, 11.0, 13.0))
        return {
            "harmonic_resonance_order_hr": round(h_r, 3),
            "resonance_frequency_hz": round(f_r_hz, 1),
            "risk_of_5th_7th_amplification": near_5th_or_7th,
            "recommended_detuning_reactor_pct": 7.0 if near_5th_or_7th else 0.0,
        }


class SuperSemiconductorMedicalSteamKernel:
    """Semiconductor Fab Tool Vibration Isolation (VC-E), NFPA 99 Medical Gas & Steam Condensate Flash Recovery."""

    VC_LIMITS_UM_S: Dict[str, float] = {
        "VC-A": 50.0,
        "VC-B": 25.0,
        "VC-C": 12.5,
        "VC-D": 6.25,
        "VC-E": 3.125,
    }

    @classmethod
    def vibration_isolation_transmissibility(
        cls,
        disturbing_freq_hz: float,
        isolator_natural_freq_fn_hz: float,
        damping_ratio_zeta: float = 0.05,
        input_floor_velocity_um_s: float = 25.0,
        target_vc_class: str = "VC-E",
    ) -> Dict[str, Any]:
        """Computes SDOF Vibration Transmissibility T and checks compliance against Generic Vibration Criteria (VC-A..VC-E)."""
        r = disturbing_freq_hz / max(1e-4, isolator_natural_freq_fn_hz)
        num = 1.0 + (2.0 * damping_ratio_zeta * r) ** 2
        den = ((1.0 - (r ** 2)) ** 2) + ((2.0 * damping_ratio_zeta * r) ** 2)
        transmissibility = math.sqrt(num / max(1e-12, den))
        transmitted_vel_um_s = input_floor_velocity_um_s * transmissibility
        limit_um_s = cls.VC_LIMITS_UM_S.get(target_vc_class.upper().strip(), 3.125)
        return {
            "frequency_ratio_r": round(r, 3),
            "transmissibility_T": round(transmissibility, 4),
            "isolation_efficiency_pct": round(max(0.0, (1.0 - transmissibility) * 100.0), 2),
            "transmitted_velocity_um_s": round(transmitted_vel_um_s, 3),
            "vc_limit_um_s": limit_um_s,
            "meets_vc_criterion": transmitted_vel_um_s <= limit_um_s,
        }

    @staticmethod
    def steam_condensate_flash_steam(
        condensate_mass_flow_kg_hr: float,
        high_pressure_sensible_hf1_kj_kg: float,
        low_pressure_sensible_hf2_kj_kg: float,
        low_pressure_latent_hfg2_kj_kg: float,
    ) -> Dict[str, Any]:
        """Thermodynamic Flash Steam Fraction x = (hf1 - hf2) / hfg2 and recovered flash steam mass flow."""
        flash_fraction = max(0.0, (high_pressure_sensible_hf1_kj_kg - low_pressure_sensible_hf2_kj_kg) / max(1.0, low_pressure_latent_hfg2_kj_kg))
        flash_mass_kg_hr = condensate_mass_flow_kg_hr * flash_fraction
        return {
            "flash_steam_fraction": round(flash_fraction, 4),
            "flash_steam_pct": round(flash_fraction * 100.0, 2),
            "flash_steam_kg_hr": round(flash_mass_kg_hr, 2),
            "remaining_liquid_condensate_kg_hr": round(condensate_mass_flow_kg_hr - flash_mass_kg_hr, 2),
        }


class SuperReliabilityFireSteelAcousticsKernel:
    """IEC 61508 SIL / PFDavg Voting Reliability, Eurocode 3 Structural Fire Steel & Mass-Law STC Acoustics."""

    @staticmethod
    def sil_pfd_avg_voting_architecture(
        lambda_du_per_hour: float,
        proof_test_interval_ti_hours: float = 8760.0,
        common_cause_beta: float = 0.05,
        architecture: str = "1oo2",
    ) -> Dict[str, Any]:
        """IEC 61508 Simplified PFD_avg and SIL Classification (SIL 1..4) for 1oo1, 1oo2, and 2oo3 SIS loops."""
        arch = architecture.lower().strip()
        lt = lambda_du_per_hour * proof_test_interval_ti_hours
        if arch == "1oo1":
            pfd = 0.5 * lt
        elif arch == "1oo2":
            pfd = (((1.0 - common_cause_beta) * lt) ** 2) / 3.0 + 0.5 * common_cause_beta * lt
        elif arch == "2oo3":
            pfd = ((1.0 - common_cause_beta) * lt) ** 2 + 0.5 * common_cause_beta * lt
        else:
            raise ValueError(f"Unsupported SIS voting architecture: {architecture}")

        rrf = 1.0 / max(1e-12, pfd)
        if 1e-5 <= pfd < 1e-4:
            sil = 4
        elif 1e-4 <= pfd < 1e-3:
            sil = 3
        elif 1e-3 <= pfd < 1e-2:
            sil = 2
        elif 1e-2 <= pfd < 1e-1:
            sil = 1
        else:
            sil = 0
        return {
            "architecture": arch,
            "pfd_avg": round(pfd, 7),
            "risk_reduction_factor_rrf": round(rrf, 1),
            "achieved_sil": sil,
        }

    @staticmethod
    def eurocode3_steel_fire_reduction(steel_temp_c: float) -> Dict[str, Any]:
        """EN 1993-1-2 Table 3.1 Structural Steel Yield Strength (k_y,theta) & Elastic Modulus (k_E,theta) Reduction at Elevated Temp."""
        # Piecewise linear interpolation table (Temp C: (ky, kE))
        table = [
            (20.0, 1.000, 1.000),
            (100.0, 1.000, 1.000),
            (200.0, 1.000, 0.900),
            (300.0, 1.000, 0.800),
            (400.0, 1.000, 0.700),
            (500.0, 0.780, 0.600),
            (600.0, 0.470, 0.310),
            (700.0, 0.230, 0.130),
            (800.0, 0.110, 0.090),
            (900.0, 0.060, 0.0675),
            (1000.0, 0.040, 0.045),
        ]
        t = max(20.0, min(1000.0, float(steel_temp_c)))
        ky, ke = 0.04, 0.045
        for i in range(len(table) - 1):
            t0, ky0, ke0 = table[i]
            t1, ky1, ke1 = table[i + 1]
            if t0 <= t <= t1:
                frac = (t - t0) / (t1 - t0)
                ky = ky0 + frac * (ky1 - ky0)
                ke = ke0 + frac * (ke1 - ke0)
                break
        return {
            "steel_temp_c": round(t, 1),
            "k_y_theta_yield_factor": round(ky, 4),
            "k_E_theta_modulus_factor": round(ke, 4),
        }


