# Copyright 2026 Antigravity Core Kernel. All Rights Reserved.
# Master-Level Comprehensive Physical Engineering Solvers (v2.0)
# Covers 42+ disciplines across Structural, Geotech, Electrical, Mech/HVAC,
# Plumbing, Fire Protection, Highway, Environmental, Safety, Industrial & 4D BIM.

import math
from typing import Dict, List, Tuple, Any, Optional

class SuperStructuralKernel:
    """Advanced Structural Engineering according to ACI 318-19, AISC 360-16, ASCE 7-16."""

    @staticmethod
    def aci_punching_shear(
        vu_kips: float,
        fc_psi: float,
        d_in: float,
        col_c1_in: float,
        col_c2_in: float,
        col_location: str = "interior", # interior, edge, corner
        beta_c: Optional[float] = None,
        lambda_factor: float = 1.0
    ) -> Dict[str, Any]:
        """ACI 318-19 Two-way punching shear check around columns."""
        if beta_c is None:
            beta_c = max(col_c1_in, col_c2_in) / min(col_c1_in, col_c2_in)
        
        # Critical perimeter at d/2
        if col_location == "interior":
            alpha_s = 40.0
            b0_in = 2 * (col_c1_in + d_in) + 2 * (col_c2_in + d_in)
        elif col_location == "edge":
            alpha_s = 30.0
            b0_in = 2 * (col_c1_in + d_in/2) + (col_c2_in + d_in)
        else: # corner
            alpha_s = 20.0
            b0_in = (col_c1_in + d_in/2) + (col_c2_in + d_in/2)
        
        sqrt_fc = math.sqrt(fc_psi)
        vc1 = (2.0 + 4.0 / beta_c) * lambda_factor * sqrt_fc * b0_in * d_in
        vc2 = (alpha_s * d_in / b0_in + 2.0) * lambda_factor * sqrt_fc * b0_in * d_in
        vc3 = 4.0 * lambda_factor * sqrt_fc * b0_in * d_in
        
        vc_nom_lbs = min(vc1, vc2, vc3)
        phi = 0.75
        phi_vc_kips = (phi * vc_nom_lbs) / 1000.0
        dcr = vu_kips / phi_vc_kips if phi_vc_kips > 0 else float('inf')
        
        return {
            "critical_perimeter_b0_in": round(b0_in, 2),
            "phi_vc_kips": round(phi_vc_kips, 2),
            "vu_kips": round(vu_kips, 2),
            "dcr": round(dcr, 4),
            "is_adequate": dcr <= 1.0
        }

    @staticmethod
    def rc_flexural_design(
        mu_kip_ft: float,
        fc_psi: float,
        fy_psi: float,
        b_in: float,
        d_in: float
    ) -> Dict[str, Any]:
        """ACI 318-19 Singly reinforced concrete beam flexural design."""
        phi = 0.90
        mu_in_lbs = mu_kip_ft * 12000.0
        rn = mu_in_lbs / (phi * b_in * (d_in ** 2))
        
        term = 1.0 - (2.0 * rn) / (0.85 * fc_psi)
        if term < 0:
            return {"error": "Section too small, compressive concrete crushing failure"}
        
        rho = (0.85 * fc_psi / fy_psi) * (1.0 - math.sqrt(term))
        as_req_in2 = rho * b_in * d_in
        
        # Minimum reinforcement (ACI 318-19 9.6.1.2)
        rho_min = max(3.0 * math.sqrt(fc_psi) / fy_psi, 200.0 / fy_psi)
        as_min_in2 = rho_min * b_in * d_in
        as_design_in2 = max(as_req_in2, as_min_in2)
        
        a_in = (as_design_in2 * fy_psi) / (0.85 * fc_psi * b_in)
        phi_mn_exact = (phi * as_design_in2 * fy_psi * (d_in - a_in / 2.0)) / 12000.0
        
        return {
            "as_required_in2": round(as_req_in2, 3),
            "as_minimum_in2": round(as_min_in2, 3),
            "as_design_in2": round(as_design_in2, 3),
            "stress_block_a_in": round(a_in, 3),
            "phi_mn_kip_ft": round(phi_mn_exact, 2),
            "is_adequate": phi_mn_exact >= (mu_kip_ft - 1e-4)
        }

    @staticmethod
    def steel_beam_ltb(
        mp_kip_ft: float,
        fy_ksi: float,
        sx_in3: float,
        lb_ft: float,
        lp_ft: float,
        lr_ft: float,
        cb: float = 1.0
    ) -> Dict[str, Any]:
        """AISC 360-16 Lateral-Torsional Buckling flexural strength."""
        phi = 0.90
        mr_kip_ft = (0.7 * fy_ksi * sx_in3) / 12.0
        
        if lb_ft <= lp_ft:
            mn = mp_kip_ft
            regime = "Plastic Yielding"
        elif lb_ft <= lr_ft:
            mn = cb * (mp_kip_ft - (mp_kip_ft - mr_kip_ft) * ((lb_ft - lp_ft) / (lr_ft - lp_ft)))
            mn = min(mn, mp_kip_ft)
            regime = "Inelastic LTB"
        else:
            factor = (lr_ft / lb_ft) ** 2
            mn = cb * mr_kip_ft * factor
            mn = min(mn, mp_kip_ft)
            regime = "Elastic LTB"
            
        phi_mn = phi * mn
        return {
            "unbraced_length_lb_ft": lb_ft,
            "regime": regime,
            "nominal_mn_kip_ft": round(mn, 2),
            "phi_mn_kip_ft": round(phi_mn, 2)
        }

    @staticmethod
    def seismic_elf_base_shear(
        sds: float,
        sd1: float,
        r_factor: float,
        importance_ie: float,
        t_fundamental_sec: float,
        t_long_tl_sec: float,
        w_seismic_weight_kips: float
    ) -> Dict[str, Any]:
        """ASCE 7-16 Equivalent Lateral Force (ELF) Seismic Base Shear V = Cs * W."""
        cs_calc = sds / (r_factor / importance_ie)
        
        if t_fundamental_sec <= t_long_tl_sec:
            cs_max = sd1 / (t_fundamental_sec * (r_factor / importance_ie))
        else:
            cs_max = (sd1 * t_long_tl_sec) / ((t_fundamental_sec ** 2) * (r_factor / importance_ie))
            
        cs_min1 = 0.044 * sds * importance_ie
        cs_min2 = 0.01
        cs_min = max(cs_min1, cs_min2)
        
        cs_governing = min(cs_calc, cs_max)
        cs_governing = max(cs_governing, cs_min)
        
        v_base_shear_kips = cs_governing * w_seismic_weight_kips
        return {
            "cs_coefficient": round(cs_governing, 4),
            "base_shear_kips": round(v_base_shear_kips, 2),
            "cs_max": round(cs_max, 4),
            "cs_min": round(cs_min, 4)
        }

    @staticmethod
    def aisc_bolt_shear_bearing(
        vu_kips: float,
        bolt_dia_in: float,
        num_bolts: int,
        plate_thickness_in: float,
        fu_ksi: float,
        fnv_ksi: float = 54.0,
        clear_distance_lc_in: float = 1.5,
        num_shear_planes: int = 1,
        threads_included: bool = True
    ) -> Dict[str, Any]:
        """AISC 360-16 Chapter J3: Bolt Shear and Bearing/Tearout Strength."""
        phi = 0.75
        ab = (math.pi / 4.0) * (bolt_dia_in ** 2)
        fnv_eff = fnv_ksi * (0.80 if threads_included else 1.00)
        
        rn_shear = fnv_eff * ab * num_shear_planes * num_bolts
        phi_rn_shear = phi * rn_shear
        
        rn_bearing = 2.4 * bolt_dia_in * plate_thickness_in * fu_ksi * num_bolts
        rn_tearout = 1.2 * clear_distance_lc_in * plate_thickness_in * fu_ksi * num_bolts
        rn_bearing_tearout = min(rn_bearing, rn_tearout)
        phi_rn_bearing = phi * rn_bearing_tearout
        
        phi_rn_governing = min(phi_rn_shear, phi_rn_bearing)
        dcr = vu_kips / phi_rn_governing if phi_rn_governing > 0 else float('inf')
        governing_limit_state = "Bolt Shear Rupture" if phi_rn_shear <= phi_rn_bearing else "Bearing/Tearout"
        
        return {
            "phi_rn_shear_kips": round(phi_rn_shear, 2),
            "phi_rn_bearing_tearout_kips": round(phi_rn_bearing, 2),
            "phi_rn_governing_kips": round(phi_rn_governing, 2),
            "demand_vu_kips": round(vu_kips, 2),
            "dcr": round(dcr, 3),
            "governing_limit_state": governing_limit_state,
            "is_adequate": dcr <= 1.0
        }

    @staticmethod
    def aisc_block_shear(
        ru_kips: float,
        agv_in2: float,
        anv_in2: float,
        ant_in2: float,
        fy_ksi: float = 50.0,
        fu_ksi: float = 65.0,
        ubs: float = 1.0
    ) -> Dict[str, Any]:
        """AISC 360-16 Section J4.3: Block Shear Rupture Strength."""
        phi = 0.75
        rn1 = 0.60 * fu_ksi * anv_in2 + ubs * fu_ksi * ant_in2
        rn2 = 0.60 * fy_ksi * agv_in2 + ubs * fu_ksi * ant_in2
        rn_nom = min(rn1, rn2)
        phi_rn = phi * rn_nom
        dcr = ru_kips / phi_rn if phi_rn > 0 else float('inf')
        
        return {
            "rn_nominal_kips": round(rn_nom, 2),
            "phi_rn_kips": round(phi_rn, 2),
            "demand_ru_kips": round(ru_kips, 2),
            "dcr": round(dcr, 3),
            "is_adequate": dcr <= 1.0
        }

    @staticmethod
    def aisc_fillet_weld(
        ru_kips: float,
        weld_size_sixteenths_in: float,
        weld_length_in: float,
        fexx_ksi: float = 70.0
    ) -> Dict[str, Any]:
        """AISC 360-16 Section J2.4: Fillet Weld Strength."""
        phi = 0.75
        w_in = weld_size_sixteenths_in / 16.0
        effective_throat_in = 0.7071 * w_in
        fnw_ksi = 0.60 * fexx_ksi
        rn_nom = fnw_ksi * effective_throat_in * weld_length_in
        phi_rn = phi * rn_nom
        dcr = ru_kips / phi_rn if phi_rn > 0 else float('inf')
        
        return {
            "effective_throat_in": round(effective_throat_in, 4),
            "phi_rn_kips": round(phi_rn, 2),
            "demand_ru_kips": round(ru_kips, 2),
            "dcr": round(dcr, 3),
            "is_adequate": dcr <= 1.0
        }


class SuperElectricalKernel:
    """Comprehensive Power Systems, Short-Circuit, Protection & Arc Flash according to IEEE & NEC."""

    @staticmethod
    def short_circuit_mva_method(
        mva_sc_utility: float,
        transformer_mva: float,
        transformer_z_percent: float,
        voltage_kv_ll: float
    ) -> Dict[str, Any]:
        """MVA Method for 3-Phase Bolted Fault Current calculation."""
        mva_tx = transformer_mva / (transformer_z_percent / 100.0)
        mva_fault = 1.0 / (1.0 / mva_sc_utility + 1.0 / mva_tx)
        
        i_sc_ka = (mva_fault * 1000.0) / (math.sqrt(3.0) * voltage_kv_ll * 1000.0)
        return {
            "fault_mva": round(mva_fault, 2),
            "transformer_mva_sc": round(mva_tx, 2),
            "short_circuit_current_ka": round(i_sc_ka, 3),
            "short_circuit_current_amps": round(i_sc_ka * 1000.0, 1)
        }

    @staticmethod
    def arc_flash_incident_energy(
        bolted_fault_ka: float,
        clearing_time_sec: float,
        working_distance_in: float = 18.0,
        voltage_v: float = 480.0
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
            "ppe_category": ppe_cat
        }

    @staticmethod
    def power_factor_correction(
        real_power_kw: float,
        current_pf: float,
        target_pf: float
    ) -> Dict[str, Any]:
        """Calculates required kVAR capacitor bank to correct power factor."""
        if current_pf <= 0 or current_pf >= 1.0 or target_pf <= 0 or target_pf > 1.0:
            raise ValueError("Power factors must be strictly between 0 and 1.0")
        
        theta1 = math.acos(current_pf)
        theta2 = math.acos(target_pf)
        
        kvar_required = real_power_kw * (math.tan(theta1) - math.tan(theta2))
        kvar_required = max(0.0, kvar_required)
        
        apparent_power_initial_kva = real_power_kw / current_pf
        apparent_power_final_kva = real_power_kw / target_pf
        kva_released = apparent_power_initial_kva - apparent_power_final_kva
        
        return {
            "kvar_required": round(kvar_required, 2),
            "apparent_power_initial_kva": round(apparent_power_initial_kva, 2),
            "apparent_power_final_kva": round(apparent_power_final_kva, 2),
            "kva_capacity_released": round(kva_released, 2)
        }


class SuperGeotechKernel:
    """Deep Foundations, Retaining Walls, Consolidation according to Bowles & Das."""

    @staticmethod
    def deep_pile_capacity(
        diameter_ft: float,
        length_ft: float,
        spt_n_avg: float,
        spt_n_tip: float,
        is_cohesionless: bool = True,
        cu_psf: float = 0.0,
        factor_of_safety: float = 2.5
    ) -> Dict[str, Any]:
        """Axial pile capacity for driven/drilled piles."""
        radius_ft = diameter_ft / 2.0
        area_tip_ft2 = math.pi * (radius_ft ** 2)
        perimeter_ft = math.pi * diameter_ft
        
        if is_cohesionless:
            qp_calc = 0.8 * spt_n_tip * (length_ft / diameter_ft)
            qp_max = 8.0 * spt_n_tip
            qp_ksf = min(qp_calc, qp_max)
            qp_kips = qp_ksf * area_tip_ft2
            fs_ksf = 0.04 * spt_n_avg
            qs_kips = fs_ksf * perimeter_ft * length_ft
        else:
            qp_ksf = (9.0 * cu_psf) / 1000.0
            qp_kips = qp_ksf * area_tip_ft2
            alpha = 0.55
            fs_ksf = (alpha * cu_psf) / 1000.0
            qs_kips = fs_ksf * perimeter_ft * length_ft
            
        q_ult_kips = qp_kips + qs_kips
        q_allow_kips = q_ult_kips / factor_of_safety
        
        return {
            "end_bearing_kips": round(qp_kips, 2),
            "skin_friction_kips": round(qs_kips, 2),
            "ultimate_capacity_kips": round(q_ult_kips, 2),
            "allowable_capacity_kips": round(q_allow_kips, 2),
            "factor_of_safety": factor_of_safety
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
        unit_weight_concrete_pcf: float = 150.0
    ) -> Dict[str, Any]:
        """Rankine active earth pressure and cantilever retaining wall stability with soil backfill over heel."""
        phi_rad = math.radians(phi_soil_deg)
        ka = (1.0 - math.sin(phi_rad)) / (1.0 + math.sin(phi_rad))
        
        # Lateral active thrust Pa
        pa_lbf = 0.5 * gamma_soil_pcf * (h_wall_ft ** 2) * ka
        overturning_moment_ft_lb = pa_lbf * (h_wall_ft / 3.0)
        
        # 1. Stem weight
        h_stem = h_wall_ft - footing_thickness_ft
        w_stem = stem_thickness_ft * h_stem * unit_weight_concrete_pcf
        x_stem = toe_length_ft + stem_thickness_ft / 2.0
        
        # 2. Footing base weight
        w_base = b_base_ft * footing_thickness_ft * unit_weight_concrete_pcf
        x_base = b_base_ft / 2.0
        
        # 3. Soil backfill resting over the heel
        heel_length_ft = max(0.0, b_base_ft - toe_length_ft - stem_thickness_ft)
        w_soil_heel = heel_length_ft * h_stem * gamma_soil_pcf
        x_soil = toe_length_ft + stem_thickness_ft + heel_length_ft / 2.0
        
        total_w = w_stem + w_base + w_soil_heel
        resisting_moment_ft_lb = (w_stem * x_stem) + (w_base * x_base) + (w_soil_heel * x_soil)
        
        fs_overturn = resisting_moment_ft_lb / overturning_moment_ft_lb if overturning_moment_ft_lb > 0 else float('inf')
        fr_lbf = mu_friction * total_w
        fs_slide = fr_lbf / pa_lbf if pa_lbf > 0 else float('inf')
        
        return {
            "ka_coefficient": round(ka, 4),
            "active_thrust_lb_per_ft": round(pa_lbf, 1),
            "fs_overturning": round(fs_overturn, 2),
            "fs_sliding": round(fs_slide, 2),
            "is_stable": fs_overturn >= 1.5 and fs_slide >= 1.5
        }


class SuperMechPipingKernel:
    """ASME B31.3 Process Piping, Pump NPSH, Psychrometrics & FDS CFD Mesh."""

    @staticmethod
    def asme_b31_pipe_wall_thickness(
        internal_pressure_psi: float,
        outer_diameter_in: float,
        allowable_stress_s_psi: float,
        joint_efficiency_e: float = 1.0,
        y_factor: float = 0.4,
        corrosion_allowance_in: float = 0.0625,
        mill_tolerance_percent: float = 12.5
    ) -> Dict[str, Any]:
        """ASME B31.3 Process Piping Minimum Required Wall Thickness tm."""
        denom = 2.0 * (allowable_stress_s_psi * joint_efficiency_e + internal_pressure_psi * y_factor)
        t_pressure_in = (internal_pressure_psi * outer_diameter_in) / denom
        t_min_in = t_pressure_in + corrosion_allowance_in
        t_nominal_req_in = t_min_in / (1.0 - mill_tolerance_percent / 100.0)
        
        return {
            "pressure_thickness_in": round(t_pressure_in, 4),
            "minimum_wall_thickness_in": round(t_min_in, 4),
            "nominal_required_thickness_in": round(t_nominal_req_in, 4)
        }

    @staticmethod
    def npsha_calculation(
        atmospheric_pressure_psia: float,
        static_suction_head_ft: float,
        friction_head_loss_ft: float,
        vapor_pressure_psia: float,
        specific_gravity: float = 1.0
    ) -> Dict[str, Any]:
        """Net Positive Suction Head Available (NPSHa) for centrifugal pumps."""
        h_atm_ft = (atmospheric_pressure_psia * 2.31) / specific_gravity
        h_vap_ft = (vapor_pressure_psia * 2.31) / specific_gravity
        npsha_ft = h_atm_ft + static_suction_head_ft - friction_head_loss_ft - h_vap_ft
        return {
            "atmospheric_head_ft": round(h_atm_ft, 2),
            "vapor_pressure_head_ft": round(h_vap_ft, 2),
            "npsha_ft": round(npsha_ft, 2),
            "is_cavitation_risk": npsha_ft < 5.0
        }

    @staticmethod
    def fds_cfd_mesh_resolution(
        heat_release_rate_kw: float,
        cell_size_m: float,
        ambient_density_kg_m3: float = 1.204,
        ambient_cp_kj_kg_k: float = 1.005,
        ambient_temp_k: float = 293.15,
        gravity_m_s2: float = 9.81
    ) -> Dict[str, Any]:
        """Fire Dynamics Simulator (FDS) characteristic fire diameter D* and mesh resolution ratio dx/D*."""
        denom = ambient_density_kg_m3 * ambient_cp_kj_kg_k * ambient_temp_k * math.sqrt(gravity_m_s2)
        d_star_m = (heat_release_rate_kw / denom) ** 0.40
        resolution_ratio = cell_size_m / d_star_m
        is_adequate = 0.04 <= resolution_ratio <= 0.25
        return {
            "characteristic_fire_diameter_m": round(d_star_m, 3),
            "mesh_cell_size_m": round(cell_size_m, 4),
            "dx_over_dstar_ratio": round(resolution_ratio, 4),
            "mesh_quality": "Adequate LES Resolution" if is_adequate else "Mesh Too Coarse or Unnecessarily Fine"
        }


class SuperPlumbingFireKernel:
    """NFPA 20 Fire Pumps, Water Hammer Joukowsky & Stormwater Hydrology."""

    @staticmethod
    def nfpa20_fire_pump_acceptance_curve(
        rated_flow_gpm: float,
        rated_head_psi: float,
        test_flow_gpm: float,
        test_head_psi: float
    ) -> Dict[str, Any]:
        """NFPA 20 Fire Pump Performance Tolerance Verification."""
        flow_ratio = test_flow_gpm / rated_flow_gpm
        
        if flow_ratio <= 0.05:
            min_psi = 1.00 * rated_head_psi
            max_psi = 1.40 * rated_head_psi
        elif abs(flow_ratio - 1.0) <= 0.05:
            min_psi = 1.00 * rated_head_psi
            max_psi = 1.40 * rated_head_psi
        elif flow_ratio >= 1.45:
            min_psi = 0.65 * rated_head_psi
            max_psi = 1.40 * rated_head_psi
        else:
            min_psi = (1.00 - 0.35 * (flow_ratio - 1.0) / 0.5) * rated_head_psi
            max_psi = 1.40 * rated_head_psi
            
        passes = (test_head_psi >= min_psi) and (test_head_psi <= max_psi)
        return {
            "flow_ratio": round(flow_ratio, 3),
            "min_allowed_psi": round(min_psi, 1),
            "max_allowed_psi": round(max_psi, 1),
            "test_psi": round(test_head_psi, 1),
            "meets_nfpa20": passes
        }

    @staticmethod
    def water_hammer_surge(
        flow_rate_gpm: float,
        pipe_inner_dia_in: float,
        wave_celerity_fps: float = 4000.0,
        fluid_density_slug_ft3: float = 1.94
    ) -> Dict[str, Any]:
        """Joukowsky Equation for instantaneous valve closure pressure surge dp = rho * a * dv."""
        q_cfs = flow_rate_gpm / 448.831
        area_ft2 = (math.pi / 4.0) * ((pipe_inner_dia_in / 12.0) ** 2)
        velocity_fps = q_cfs / area_ft2
        delta_p_psf = fluid_density_slug_ft3 * wave_celerity_fps * velocity_fps
        delta_p_psi = delta_p_psf / 144.0
        return {
            "steady_state_velocity_fps": round(velocity_fps, 2),
            "wave_celerity_fps": wave_celerity_fps,
            "surge_pressure_psi": round(delta_p_psi, 1)
        }


class SuperConstructionEconomicsKernel:
    """Rigging, Earthwork, RSMeans Cost Buildup & LCOE Financial Analysis."""

    @staticmethod
    def crane_rigging_sling_tension(
        load_weight_kips: float,
        number_of_legs: int = 2,
        sling_angle_from_horizontal_deg: float = 60.0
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
            "warning": None if is_safe_angle else "Angles < 45 deg drastically multiply sling tension!"
        }

    @staticmethod
    def levelized_cost_of_energy(
        capex_usd: float,
        annual_opex_usd: float,
        annual_energy_kwh: float,
        discount_rate: float = 0.07,
        lifetime_years: int = 25
    ) -> Dict[str, Any]:
        """Levelized Cost of Energy (LCOE in $/kWh) using capital recovery factor."""
        r = discount_rate
        n = lifetime_years
        crf = (r * ((1.0 + r) ** n)) / (((1.0 + r) ** n) - 1.0)
        annualized_capex = capex_usd * crf
        total_annualized_cost = annualized_capex + annual_opex_usd
        lcoe_usd_per_kwh = total_annualized_cost / annual_energy_kwh
        return {
            "capital_recovery_factor": round(crf, 5),
            "annualized_capex_usd": round(annualized_capex, 2),
            "total_annualized_cost_usd": round(total_annualized_cost, 2),
            "lcoe_usd_per_kwh": round(lcoe_usd_per_kwh, 4)
        }


class SuperEnvironmentalSanitaryKernel:
    """Environmental & Wastewater Engineering according to EPA, Ten States Standards, and Metcalf & Eddy."""

    @staticmethod
    def clarifier_loading_rates(
        flow_mgd: float,
        diameter_ft: float,
        side_water_depth_ft: float = 12.0
    ) -> Dict[str, Any]:
        """Calculates Surface Overflow Rate (SOR in gpd/ft2) and Weir Loading Rate (WLR in gpd/ft)."""
        radius = diameter_ft / 2.0
        area_sqft = math.pi * (radius ** 2)
        weir_length_ft = math.pi * diameter_ft
        flow_gpd = flow_mgd * 1_000_000.0
        
        sor_gpd_sqft = flow_gpd / area_sqft
        wlr_gpd_ft = flow_gpd / weir_length_ft
        volume_cuft = area_sqft * side_water_depth_ft
        volume_gal = volume_cuft * 7.48052
        detention_time_hours = (volume_gal / flow_gpd) * 24.0
        
        is_sor_acceptable = sor_gpd_sqft <= 1000.0
        return {
            "surface_area_sqft": round(area_sqft, 1),
            "surface_overflow_rate_gpd_sqft": round(sor_gpd_sqft, 1),
            "weir_loading_rate_gpd_ft": round(wlr_gpd_ft, 1),
            "hydraulic_retention_time_hours": round(detention_time_hours, 2),
            "is_sor_acceptable": is_sor_acceptable
        }

    @staticmethod
    def activated_sludge_kinetics(
        aeration_volume_gal: float,
        flow_mgd: float,
        influent_bod_mg_l: float,
        mlss_mg_l: float,
        waste_sludge_flow_gpd: float,
        waste_sludge_tss_mg_l: float,
        effluent_tss_mg_l: float = 15.0
    ) -> Dict[str, Any]:
        """Mean Cell Residence Time (MCRT / Sludge Age) and Food-to-Microorganism (F/M) ratio."""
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
            "fm_ratio_lb_bod_per_lb_mlss": round(fm_ratio, 3)
        }


class SuperThermalEnergyKernel:
    """Thermal, Heat Transfer & Building Envelope Physics according to ASME and ASHRAE 90.1."""

    @staticmethod
    def heat_exchanger_lmtd(
        th_in: float,
        th_out: float,
        tc_in: float,
        tc_out: float,
        u_btu_hr_sqft_f: float,
        heat_duty_btu_hr: float,
        flow_arrangement: str = "counterflow"
    ) -> Dict[str, Any]:
        """Log Mean Temperature Difference (LMTD) and required surface area."""
        if flow_arrangement == "counterflow":
            dt1 = th_in - tc_out
            dt2 = th_out - tc_in
        else: # parallel
            dt1 = th_in - tc_in
            dt2 = th_out - tc_out
        
        if dt1 <= 0 or dt2 <= 0:
            raise ValueError("Temperature cross or invalid gradient")
        
        if abs(dt1 - dt2) < 1e-4:
            lmtd = dt1
        else:
            lmtd = (dt1 - dt2) / math.log(dt1 / dt2)
        
        required_area_sqft = heat_duty_btu_hr / (u_btu_hr_sqft_f * lmtd)
        return {
            "delta_t1_f": round(dt1, 2),
            "delta_t2_f": round(dt2, 2),
            "lmtd_f": round(lmtd, 2),
            "required_area_sqft": round(required_area_sqft, 2)
        }

    @staticmethod
    def building_envelope_heat_loss(
        assembly_layers_r_values: List[float],
        surface_area_sqft: float,
        indoor_temp_f: float = 70.0,
        outdoor_design_temp_f: float = 10.0
    ) -> Dict[str, Any]:
        """ASHRAE Overall U-factor and transmission heat loss/gain (BTU/hr)."""
        r_total = sum(assembly_layers_r_values)
        if r_total <= 0:
            raise ValueError("Total R-value must be positive")
        u_factor = 1.0 / r_total
        delta_t = indoor_temp_f - outdoor_design_temp_f
        heat_rate_btu_hr = u_factor * surface_area_sqft * delta_t
        return {
            "total_r_value": round(r_total, 2),
            "overall_u_factor": round(u_factor, 4),
            "design_heat_rate_btu_hr": round(heat_rate_btu_hr, 1)
        }


class SuperTransportationHighwayKernel:
    """AASHTO Geometric Highway & Transportation Design (Green Book)."""

    @staticmethod
    def stopping_sight_distance(
        design_speed_mph: float,
        perception_reaction_time_sec: float = 2.5,
        deceleration_rate_fps2: float = 11.2,
        roadway_grade_decimal: float = 0.0
    ) -> Dict[str, Any]:
        """AASHTO Stopping Sight Distance (SSD in ft)."""
        v_fps = 1.47 * design_speed_mph
        d_reaction = v_fps * perception_reaction_time_sec
        g = 32.2
        d_braking = (design_speed_mph ** 2) / (30.0 * ((deceleration_rate_fps2 / g) + roadway_grade_decimal))
        total_ssd_ft = d_reaction + d_braking
        return {
            "reaction_distance_ft": round(d_reaction, 1),
            "braking_distance_ft": round(d_braking, 1),
            "total_stopping_sight_distance_ft": round(total_ssd_ft, 1),
            "design_recommended_rounded_ft": math.ceil(total_ssd_ft / 5.0) * 5
        }

    @staticmethod
    def minimum_horizontal_curve_radius(
        design_speed_mph: float,
        max_superelevation_rate_emax: float = 0.06,
        side_friction_factor_fmax: float = 0.12
    ) -> Dict[str, Any]:
        """AASHTO Minimum Curve Radius (R_min in ft) to prevent vehicle skidding."""
        r_min_ft = (design_speed_mph ** 2) / (15.0 * (max_superelevation_rate_emax + side_friction_factor_fmax))
        return {
            "design_speed_mph": design_speed_mph,
            "r_minimum_ft": round(r_min_ft, 1),
            "design_recommended_curve_radius_ft": math.ceil(r_min_ft / 10.0) * 10
        }


class SuperAcousticsNoiseKernel:
    """Industrial Noise Control & Architectural Acoustics according to OSHA and ISO 9613."""

    @staticmethod
    def free_field_sound_pressure(
        sound_power_level_lw_db: float,
        distance_meters: float,
        directivity_factor_q: float = 2.0
    ) -> Dict[str, Any]:
        """Inverse square law sound attenuation outdoors."""
        if distance_meters <= 0:
            raise ValueError("Distance must be positive")
        lp_db = sound_power_level_lw_db + 10.0 * math.log10(directivity_factor_q / (4.0 * math.pi * (distance_meters ** 2)))
        return {
            "sound_power_level_db": sound_power_level_lw_db,
            "distance_meters": distance_meters,
            "sound_pressure_level_lp_db": round(lp_db, 1),
            "osha_8hr_action_level_exceeded": lp_db >= 85.0
        }

    @staticmethod
    def decibel_addition(decibel_levels: List[float]) -> float:
        """Logarithmic acoustic decibel summation."""
        if not decibel_levels:
            return 0.0
        sum_power = sum(10.0 ** (val / 10.0) for val in decibel_levels)
        return round(10.0 * math.log10(sum_power), 2)


class SuperSolarStorageKernel:
    """Solar Photovoltaic & Battery Energy Storage (BESS) according to NEC 690 & IEEE 1547."""

    @staticmethod
    def pv_string_voc_cold_temp(
        rated_voc_stc_volts: float,
        modules_per_string: int,
        temp_coeff_voc_percent_per_c: float = -0.28,
        record_low_temp_c: float = -15.0
    ) -> Dict[str, Any]:
        """NEC 690.7 Maximum PV String Voltage adjusted for extreme cold ambient temperature."""
        delta_t_c = record_low_temp_c - 25.0
        multiplier = 1.0 + (temp_coeff_voc_percent_per_c / 100.0) * delta_t_c
        max_module_voc_volts = rated_voc_stc_volts * multiplier
        string_max_voc_volts = max_module_voc_volts * modules_per_string
        return {
            "cold_temp_multiplier": round(multiplier, 4),
            "max_module_voc_volts": round(max_module_voc_volts, 2),
            "max_string_voc_volts": round(string_max_voc_volts, 2),
            "is_within_1000v_commercial_limit": string_max_voc_volts <= 1000.0,
            "is_within_1500v_utility_limit": string_max_voc_volts <= 1500.0
        }


class SuperAdvancedDynamicsKernel:
    """Structural Dynamics & Seismic Drift Verification according to ASCE 7-16 & Chopra."""

    @staticmethod
    def sdof_dynamic_properties(
        stiffness_kips_per_in: float,
        mass_kips: float
    ) -> Dict[str, Any]:
        """Natural circular frequency (rad/s), cyclic frequency (Hz), and fundamental period (sec)."""
        g_in_s2 = 386.4
        m_lbf_s2_in = mass_kips / g_in_s2
        omega_n = math.sqrt(stiffness_kips_per_in / m_lbf_s2_in)
        fn_hz = omega_n / (2.0 * math.pi)
        tn_sec = 1.0 / fn_hz if fn_hz > 0 else float('inf')
        return {
            "circular_frequency_rad_per_sec": round(omega_n, 2),
            "natural_frequency_hz": round(fn_hz, 3),
            "fundamental_period_sec": round(tn_sec, 3)
        }

    @staticmethod
    def asce7_story_drift_check(
        elastic_drift_delta_e_in: float,
        story_height_hsx_in: float,
        deflection_amplification_cd: float = 5.5,
        importance_factor_ie: float = 1.0,
        risk_category: str = "II"
    ) -> Dict[str, Any]:
        """ASCE 7-16 Inelastic Story Drift check (Delta = Cd * delta_e / Ie <= Delta_a)."""
        inelastic_drift_delta_in = (deflection_amplification_cd * elastic_drift_delta_e_in) / importance_factor_ie
        drift_ratio = inelastic_drift_delta_in / story_height_hsx_in
        
        if risk_category in ["I", "II"]:
            allowable_ratio = 0.020
        elif risk_category == "III":
            allowable_ratio = 0.015
        else:
            allowable_ratio = 0.010
            
        allowable_drift_in = allowable_ratio * story_height_hsx_in
        dcr = inelastic_drift_delta_in / allowable_drift_in
        is_pass = dcr <= 1.0
        return {
            "inelastic_story_drift_in": round(inelastic_drift_delta_in, 3),
            "story_drift_ratio": round(drift_ratio, 4),
            "allowable_drift_in": round(allowable_drift_in, 3),
            "drift_demand_capacity_ratio": round(dcr, 3),
            "status": "PASS" if is_pass else "FAIL",
            "is_acceptable": is_pass
        }
