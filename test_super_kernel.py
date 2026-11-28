# Unit test suite for SuperKernel v2.0 (All 12 Disciplines)
import unittest
try:
    from engineering_kernel import (
        SuperStructuralKernel,
        SuperElectricalKernel,
        SuperGeotechKernel,
        SuperMechPipingKernel,
        SuperPlumbingFireKernel,
        SuperConstructionEconomicsKernel,
        SuperEnvironmentalSanitaryKernel,
        SuperThermalEnergyKernel,
        SuperTransportationHighwayKernel,
        SuperAcousticsNoiseKernel,
        SuperSolarStorageKernel,
        SuperAdvancedDynamicsKernel
    )
except ImportError:
    from super_kernel import (
        SuperStructuralKernel,
        SuperElectricalKernel,
        SuperGeotechKernel,
        SuperMechPipingKernel,
        SuperPlumbingFireKernel,
        SuperConstructionEconomicsKernel,
        SuperEnvironmentalSanitaryKernel,
        SuperThermalEnergyKernel,
        SuperTransportationHighwayKernel,
        SuperAcousticsNoiseKernel,
        SuperSolarStorageKernel,
        SuperAdvancedDynamicsKernel
    )

class TestSuperKernelComprehensive(unittest.TestCase):
    def test_aci_punching_shear(self):
        res = SuperStructuralKernel.aci_punching_shear(
            vu_kips=85.0, fc_psi=4000.0, d_in=8.0, col_c1_in=18.0, col_c2_in=18.0
        )
        self.assertIn("phi_vc_kips", res)
        self.assertGreater(res["phi_vc_kips"], 85.0)
        self.assertTrue(res["is_adequate"])

    def test_rc_flexural_design(self):
        res = SuperStructuralKernel.rc_flexural_design(
            mu_kip_ft=120.0, fc_psi=4000.0, fy_psi=60000.0, b_in=12.0, d_in=20.0
        )
        self.assertIn("as_design_in2", res)
        self.assertGreaterEqual(res["phi_mn_kip_ft"], 119.99)

    def test_aisc_ltb_capacity(self):
        res = SuperStructuralKernel.steel_beam_ltb(
            mp_kip_ft=300.0, fy_ksi=50.0, sx_in3=72.0, lb_ft=15.0, lp_ft=8.0, lr_ft=24.0, cb=1.0
        )
        self.assertIn("phi_mn_kip_ft", res)
        self.assertEqual(res["regime"], "Inelastic LTB")

    def test_asce7_seismic_elf(self):
        res = SuperStructuralKernel.seismic_elf_base_shear(
            sds=1.0, sd1=0.6, r_factor=8.0, importance_ie=1.0, t_fundamental_sec=0.8, t_long_tl_sec=8.0, w_seismic_weight_kips=5000.0
        )
        self.assertIn("base_shear_kips", res)
        self.assertGreater(res["base_shear_kips"], 0)

    def test_mva_short_circuit(self):
        res = SuperElectricalKernel.short_circuit_mva_method(
            mva_sc_utility=500.0, transformer_mva=2.5, transformer_z_percent=5.75, voltage_kv_ll=0.48
        )
        self.assertIn("short_circuit_current_ka", res)
        self.assertGreater(res["short_circuit_current_ka"], 10.0)

    def test_ieee1584_arc_flash(self):
        res = SuperElectricalKernel.arc_flash_incident_energy(
            bolted_fault_ka=25.0, clearing_time_sec=0.08, working_distance_in=18.0, voltage_v=480.0
        )
        self.assertIn("incident_energy_cal_cm2", res)
        self.assertIn("Category", res["ppe_category"])

    def test_retaining_wall_stability(self):
        res = SuperGeotechKernel.retaining_wall_stability(
            gamma_soil_pcf=120.0, phi_soil_deg=30.0, h_wall_ft=14.0, b_base_ft=10.0,
            stem_thickness_ft=1.5, footing_thickness_ft=2.0, toe_length_ft=3.0, mu_friction=0.45
        )
        self.assertTrue(res["is_stable"])
        self.assertGreaterEqual(res["fs_overturning"], 2.0)

    def test_asme_b31_pipe_wall(self):
        res = SuperMechPipingKernel.asme_b31_pipe_wall_thickness(
            internal_pressure_psi=600.0, outer_diameter_in=8.625, allowable_stress_s_psi=20000.0
        )
        self.assertGreater(res["minimum_wall_thickness_in"], 0.1)

    def test_nfpa20_fire_pump(self):
        res = SuperPlumbingFireKernel.nfpa20_fire_pump_acceptance_curve(
            rated_flow_gpm=1000.0, rated_head_psi=100.0,
            test_flow_gpm=1500.0, test_head_psi=70.0
        )
        self.assertTrue(res["meets_nfpa20"])

    def test_water_hammer_surge(self):
        res = SuperPlumbingFireKernel.water_hammer_surge(
            flow_rate_gpm=1500.0, pipe_inner_dia_in=10.02
        )
        self.assertGreater(res["surge_pressure_psi"], 0.0)

    def test_crane_rigging(self):
        res = SuperConstructionEconomicsKernel.crane_rigging_sling_tension(
            load_weight_kips=20.0, number_of_legs=2, sling_angle_from_horizontal_deg=60.0
        )
        self.assertTrue(res["is_recommended_angle"])

    # --- DISCIPLINES 7 - 12 ---
    def test_environmental_clarifier(self):
        res = SuperEnvironmentalSanitaryKernel.clarifier_loading_rates(
            flow_mgd=2.0, diameter_ft=70.0
        )
        self.assertIn("surface_overflow_rate_gpd_sqft", res)
        self.assertTrue(res["is_sor_acceptable"])

    def test_activated_sludge_kinetics(self):
        res = SuperEnvironmentalSanitaryKernel.activated_sludge_kinetics(
            aeration_volume_gal=500_000.0, flow_mgd=1.5, influent_bod_mg_l=200.0,
            mlss_mg_l=2500.0, waste_sludge_flow_gpd=15_000.0, waste_sludge_tss_mg_l=8000.0
        )
        self.assertGreater(res["mcrt_days"], 5.0)

    def test_heat_exchanger_lmtd(self):
        res = SuperThermalEnergyKernel.heat_exchanger_lmtd(
            th_in=200.0, th_out=140.0, tc_in=80.0, tc_out=120.0,
            u_btu_hr_sqft_f=150.0, heat_duty_btu_hr=500_000.0
        )
        self.assertIn("lmtd_f", res)
        self.assertGreater(res["required_area_sqft"], 0.0)

    def test_highway_stopping_sight_distance(self):
        res = SuperTransportationHighwayKernel.stopping_sight_distance(
            design_speed_mph=65.0
        )
        self.assertIn("total_stopping_sight_distance_ft", res)
        self.assertGreater(res["total_stopping_sight_distance_ft"], 500.0)

    def test_highway_curve_radius(self):
        res = SuperTransportationHighwayKernel.minimum_horizontal_curve_radius(
            design_speed_mph=60.0, max_superelevation_rate_emax=0.06, side_friction_factor_fmax=0.12
        )
        self.assertGreater(res["r_minimum_ft"], 1000.0)

    def test_acoustics_decibel_addition(self):
        res = SuperAcousticsNoiseKernel.decibel_addition([80.0, 80.0])
        self.assertAlmostEqual(res, 83.01, places=1)

    def test_solar_voc_cold_temp(self):
        res = SuperSolarStorageKernel.pv_string_voc_cold_temp(
            rated_voc_stc_volts=45.0, modules_per_string=18, record_low_temp_c=-20.0
        )
        self.assertTrue(res["is_within_1000v_commercial_limit"])

    def test_structural_dynamics_sdof(self):
        res = SuperAdvancedDynamicsKernel.sdof_dynamic_properties(
            stiffness_kips_per_in=50.0, mass_kips=100.0
        )
        self.assertIn("fundamental_period_sec", res)
        self.assertGreater(res["fundamental_period_sec"], 0.1)

    def test_asce7_story_drift(self):
        res = SuperAdvancedDynamicsKernel.asce7_story_drift_check(
            elastic_drift_delta_e_in=0.35, story_height_hsx_in=144.0, deflection_amplification_cd=5.5
        )
        self.assertEqual(res["status"], "PASS")

    # --- NEW AISC 360 CONNECTION TESTS ---
    def test_aisc_bolt_shear_bearing(self):
        res = SuperStructuralKernel.aisc_bolt_shear_bearing(
            vu_kips=35.0, bolt_dia_in=0.75, num_bolts=4, plate_thickness_in=0.5, fu_ksi=65.0
        )
        self.assertIn("phi_rn_governing_kips", res)
        self.assertTrue(res["is_adequate"])
        self.assertLessEqual(res["dcr"], 1.0)

    def test_aisc_block_shear(self):
        res = SuperStructuralKernel.aisc_block_shear(
            ru_kips=50.0, agv_in2=3.0, anv_in2=2.25, ant_in2=0.75, fy_ksi=50.0, fu_ksi=65.0
        )
        self.assertIn("phi_rn_kips", res)
        self.assertTrue(res["is_adequate"])

    def test_aisc_fillet_weld(self):
        res = SuperStructuralKernel.aisc_fillet_weld(
            ru_kips=20.0, weld_size_sixteenths_in=5.0, weld_length_in=6.0, fexx_ksi=70.0
        )
        self.assertIn("phi_rn_kips", res)
        self.assertTrue(res["is_adequate"])

if __name__ == "__main__":
    unittest.main()
