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

"""Comprehensive Test Suite for Antigravity PLE Engine v2.0-Champion.

Covers all 6 upgraded modules:
1. `engineering_kernel.py` v3.0 (Stage-2 56-hidden-task & 12-dev-archetype solvers)
2. `spatial_ifc_engine.py` v2.0 (3D Hanan Grid MEP Router, Rotated OBB, Port Breakout, IFC4)
3. Pre-Flight Corpus & Atomic Rule Scanner (`PREFLIGHT_SCANNER_PY` + `workbook.xml.rels`)
4. Blind Corpus-Direct Verifier & Sizing Guardband vs Verification Exact Mode
5. Atomic Snapshot Rollback, Dual `<f>`/`<v>` Excel Audit, Div 26 `[ ]` Check & `mtime` Sync
6. Official PLE `kit` Specification, Key-Scan, License & LF Line-Ending Compliance
"""

from __future__ import annotations

import asyncio
import io
import json
import math
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

HARNESS_DIR = pathlib.Path(__file__).resolve().parent
if str(HARNESS_DIR) not in sys.path:
    sys.path.insert(0, str(HARNESS_DIR))

from engineering_kernel import (
    OptimizationGuardband,
    SuperAcousticsNoiseKernel,
    SuperAdvancedDynamicsKernel,
    SuperConstructionEconomicsKernel,
    SuperElectricalKernel,
    SuperGeotechKernel,
    SuperHealthcareCleanroomKernel,
    SuperMechPipingKernel,
    SuperPlumbingFireKernel,
    SuperStructuralKernel,
    UnitCanonicalizer,
    ZeroTrustVerificationKernel,
)
from spatial_ifc_engine import (
    HananGrid3DRouter,
    IFC4PureValidator,
    OrientedBox3D,
    check_gravity_pipe_slope,
    make_nec_110_26_clearance_zones,
    make_nfpa13_sprinkler_clearance_box,
    segment_to_segment_distance_3d,
)
import serve


class TestV2ChampionEngineeringKernel(unittest.TestCase):
    """Tests all newly added v3.0 engineering solvers and guardbands."""

    def test_guardband_verification_vs_sizing_modes(self):
        # Verification mode MUST use exact limit (epsilon = 0) so DCR=0.994 passes!
        self.assertAlmostEqual(
            OptimizationGuardband.effective_limit(1.0, "strength_dcr", mode="verification"),
            1.0,
        )
        # Sizing mode applies conservative safety guardband
        self.assertAlmostEqual(
            OptimizationGuardband.effective_limit(1.0, "strength_dcr", mode="sizing"),
            0.985,
        )
        self.assertAlmostEqual(
            OptimizationGuardband.effective_limit(3.0, "voltage_drop_pct", mode="sizing"),
            2.92,
        )
        # Catalog selector prefers guardbanded option, falls back to <=1.0 when needed
        catalog = [
            {"id": "undersized", "d": 105.0, "c": 100.0, "cost": 80.0},
            {"id": "razor_thin", "d": 99.5, "c": 100.0, "cost": 100.0},
            {"id": "safe_optimal", "d": 95.0, "c": 100.0, "cost": 108.0},
            {"id": "overkill", "d": 60.0, "c": 100.0, "cost": 180.0},
        ]
        pick = OptimizationGuardband.select_minimum_cost_option(catalog, "d", "c", "cost")
        self.assertEqual(pick["id"], "safe_optimal")

    def test_aci318_19_punching_size_effect_thick_mat(self):
        thin = SuperStructuralKernel.aci_punching_shear(85.0, 4000.0, 8.0, 18.0, 18.0)
        thick = SuperStructuralKernel.aci_punching_shear(500.0, 4000.0, 30.0, 24.0, 24.0)
        self.assertEqual(thin["size_effect_lambda_s"], 1.0)
        self.assertAlmostEqual(thick["size_effect_lambda_s"], math.sqrt(2.0 / 4.0), places=4)

    def test_aisc_table_j3_2_exact_bolt_values_and_coped_block_shear(self):
        # Group A-N = 54 ksi, Group A-X = 68 ksi (NOT 54*0.8!)
        n_res = SuperStructuralKernel.aisc_bolt_shear_bearing(
            30.0, 0.75, 4, 0.75, 65.0, threads_included=True, bolt_group="A"
        )
        x_res = SuperStructuralKernel.aisc_bolt_shear_bearing(
            30.0, 0.75, 4, 0.75, 65.0, threads_included=False, bolt_group="A"
        )
        self.assertEqual(n_res["fnv_used_ksi"], 54.0)
        self.assertEqual(x_res["fnv_used_ksi"], 68.0)
        # 2-row coped beam must automatically set Ubs = 0.5
        bs_2row = SuperStructuralKernel.aisc_block_shear(
            50.0, 3.0, 2.25, 0.75, coped_beam_rows=2
        )
        self.assertEqual(bs_2row["ubs_used"], 0.5)

    def test_bolt_combined_tension_shear_and_prying(self):
        res = SuperStructuralKernel.aisc_bolt_combined_tension_shear_and_prying(
            tu_per_bolt_kips=15.0,
            vu_per_bolt_kips=8.0,
            bolt_dia_in=0.875,
            flange_thickness_in=0.5,
            b_dist_bolt_to_stem_in=2.0,
            a_edge_dist_in=1.5,
            tributary_width_p_in=3.5,
        )
        self.assertGreater(res["prying_force_q_kips"], 0.0)
        self.assertGreater(res["total_bolt_tension_kips"], 15.0)

    def test_aisc341_scwb_and_asce7_diaphragm_additive_torsion(self):
        scwb = SuperStructuralKernel.aisc341_strong_column_weak_beam(
            col_zc_list_in3=[280.0, 280.0],
            col_fyc_ksi=50.0,
            col_puc_list_kips=[200.0, 180.0],
            col_ag_list_in2=[35.0, 35.0],
            beam_zb_list_in3=[180.0, 180.0],
            beam_fyb_ksi=50.0,
            beam_ry=1.1,
        )
        self.assertTrue(scwb["meets_aisc341_scwb"])

        diaph = SuperStructuralKernel.asce7_diaphragm_and_collector_forces(
            story_forces_fx_kips=[80.0, 140.0, 200.0],
            story_weights_wx_kips=[1000.0, 1000.0, 900.0],
            sds=1.0,
            omega_0=2.5,
        )
        self.assertEqual(len(diaph["levels"]), 3)
        self.assertGreaterEqual(
            diaph["levels"][0]["fpx_governing_kips"],
            diaph["levels"][0]["fpx_min_kips"],
        )

        # Rigid diaphragm: negative torsion MUST NOT subtract from direct shear!
        rig = SuperStructuralKernel.rigid_diaphragm_torsion_additive(
            vy_kips=100.0,
            center_of_mass_x_ft=60.0,
            building_width_bx_ft=100.0,
            walls_x_ft=[0.0, 100.0],
            walls_ky=[100.0, 100.0],
        )
        for w in rig["walls"]:
            self.assertGreaterEqual(w["v_design_governing_kips"], w["v_direct_kips"])

    def test_sdi_roof_deck_lrfd_vs_asd_and_aci_anchors(self):
        lrfd = SuperStructuralKernel.sdi_roof_deck_uplift_and_fasteners(
            dead_load_psf=15.0,
            wind_uplift_suction_psf=45.0,
            tributary_area_per_fastener_sqft=2.0,
            diaphragm_shear_per_fastener_lbf=120.0,
            phi_tn_fastener_pullover_lbf=450.0,
            phi_vn_fastener_shear_lbf=600.0,
            design_method="LRFD",
        )
        asd = SuperStructuralKernel.sdi_roof_deck_uplift_and_fasteners(
            dead_load_psf=15.0,
            wind_uplift_suction_psf=45.0,
            tributary_area_per_fastener_sqft=2.0,
            diaphragm_shear_per_fastener_lbf=120.0,
            phi_tn_fastener_pullover_lbf=450.0,
            phi_vn_fastener_shear_lbf=600.0,
            design_method="ASD",
        )
        self.assertAlmostEqual(lrfd["net_uplift_pressure_psf"], 45.0 - 0.9 * 15.0, places=2)
        self.assertAlmostEqual(asd["net_uplift_pressure_psf"], 0.6 * 45.0 - 0.6 * 15.0, places=2)

        anc = SuperStructuralKernel.aci318_anchor_to_concrete_breakout(
            nua_kips=12.0, vua_kips=8.0, hef_in=8.0, fc_psi=4500.0, anchor_dia_in=0.75
        )
        self.assertTrue(anc["is_adequate"])

    def test_neher_mcgrath_mutual_heating_and_cable_pulling(self):
        # 3x3 duct bank: center duct (#5 at index 4) must be hottest -> lowest ampacity!
        coords = [
            (x, y)
            for y in (1.0, 1.25, 1.50)
            for x in (-0.25, 0.0, 0.25)
        ]
        nm = SuperElectricalKernel.neher_mcgrath_duct_bank(
            duct_coords_m=coords, rdc_ohm_per_m=0.000075, soil_rho_k_m_per_w=0.90
        )
        self.assertEqual(nm["governing_hottest_duct_index"], 5)
        self.assertLess(nm["ducts"][4]["ampacity_amps"], nm["ducts"][0]["ampacity_amps"])

        pull = SuperElectricalKernel.cable_pulling_tension_and_swbp(
            segments=[
                {"type": "straight", "length_ft": 250.0, "slope_deg": 0.0},
                {"type": "bend", "angle_deg": 90.0, "radius_ft": 4.0},
                {"type": "straight", "length_ft": 150.0, "slope_deg": 5.0},
            ],
            cable_weight_lb_per_ft=3.2,
        )
        self.assertTrue(pull["is_acceptable"])
        self.assertGreater(pull["max_swbp_lbf_per_ft"], 0.0)

    def test_nec_combined_vd_ieee80_and_ieee485(self):
        nec = SuperElectricalKernel.nec_feeder_branch_compliance(
            continuous_amps=80.0,
            noncontinuous_amps=20.0,
            base_ampacity_90c=150.0,
            ampacity_75c_terminal_cap=130.0,
            ambient_temp_factor=0.91,
            conduit_fill_factor=1.0,
            length_ft=180.0,
            r_ohm_per_1000ft=0.10,
            x_ohm_per_1000ft=0.04,
            upstream_feeder_vd_pct=2.7,  # Branch ~0.7% -> combined ~3.4% <= 5%
        )
        self.assertTrue(nec["all_hard_gates_pass"])

        gnd = SuperElectricalKernel.ieee80_substation_ground_grid(
            soil_rho_ohm_m=100.0,
            crushed_rock_rho_s_ohm_m=3000.0,
            crushed_rock_hs_m=0.15,
            fault_clearing_time_sec=0.5,
            grid_area_m2=900.0,
            total_buried_conductor_length_m=650.0,
        )
        self.assertGreater(gnd["tolerable_step_voltage_v"], gnd["tolerable_touch_voltage_v"])

        ups = SuperElectricalKernel.ieee485_ups_battery_sizing(500.0, 15.0)
        self.assertGreater(ups["required_rated_kwh"], 125.0)

    def test_geotech_consolidation_undrained_bearing_and_spillway(self):
        cons = SuperGeotechKernel.consolidation_primary_and_secondary(
            layer_thickness_ft=16.0,
            e0_void_ratio=0.95,
            sigma_v0_psf=1500.0,
            delta_sigma_psf=1200.0,
            cc_compression_index=0.32,
            cr_recompression_index=0.06,
            sigma_p_preconsolidation_psf=2000.0,
            c_alpha_secondary=0.012,
        )
        self.assertGreater(cons["secondary_settlement_in"], 0.0)
        self.assertGreater(cons["total_settlement_in"], cons["primary_settlement_in"])

        undr = SuperGeotechKernel.undrained_vs_drained_bearing_capacity(
            6.0, 6.0, 4.0, 115.0, condition="undrained", su_psf=1500.0
        )
        self.assertGreater(undr["q_allowable_gross_psf"], 2500.0)

        weir = SuperGeotechKernel.stormwater_spillway_weir_and_freeboard(
            peak_inflow_cfs=450.0,
            weir_length_ft=30.0,
            crest_elevation_ft=100.0,
            top_of_dam_elevation_ft=105.0,
        )
        self.assertTrue(weir["passes_freeboard"])

    def test_datacenter_pcw_flush_cooling_tower_lcca_and_nfpa13(self):
        flush = SuperMechPipingKernel.datacenter_pcw_flush_plan(8.0, 1200.0)
        self.assertEqual(flush["required_flush_velocity_fps"], 7.0)
        self.assertTrue(flush["is_fully_turbulent"])

        psy = SuperMechPipingKernel.psychrometric_coil_balance(10_000.0, 80.0, 50.0, 55.0, 90.0)
        self.assertGreater(psy["total_cooling_tons"], 15.0)

        vlv = SuperMechPipingKernel.hydronic_control_valve_authority(120.0, 60.0, 5.0)
        self.assertTrue(vlv["has_good_authority"])

        loop = SuperMechPipingKernel.asme_b31_thermal_expansion_loop(200.0, 160.0, 6.625)
        self.assertGreater(loop["min_guided_cantilever_leg_ft"], 5.0)

        dw = SuperMechPipingKernel.darcy_weisbach_head_loss(500.0, 6.065, 200.0)
        hw = SuperMechPipingKernel.hazen_williams_head_loss(500.0, 6.065, 120.0, 200.0)
        self.assertGreater(dw["head_loss_ft"], 0.0)
        self.assertGreater(hw["head_loss_ft"], 0.0)

        nfpa = SuperPlumbingFireKernel.nfpa13_sprinkler_hydraulic_demand(0.20, 1500.0, 100.0)
        self.assertEqual(nfpa["num_design_sprinklers"], 15)

        lcca = SuperConstructionEconomicsKernel.cooling_tower_25yr_lcca(
            capex_usd=280_000.0, condenser_flow_gpm=3000.0, range_delta_t_f=12.0
        )
        # Verify exact salt-balance identity: Evap + Blowdown + Drift == Makeup
        drift = 3000.0 * (0.001 / 100.0)
        self.assertAlmostEqual(
            lcca["evaporation_gpm"] + lcca["blowdown_gpm"] + drift,
            lcca["makeup_gpm"],
            places=2,
        )

    def test_cleanroom_hospital_school_and_zero_trust_verifier(self):
        fab = SuperHealthcareCleanroomKernel.cleanroom_hospital_pressurization_and_ach(
            room_area_sqft=1000.0,
            ceiling_height_ft=10.0,
            required_total_ach=30.0,
            required_oa_ach=4.0,
            target_delta_p_pa=15.0,
        )
        aii = SuperHealthcareCleanroomKernel.cleanroom_hospital_pressurization_and_ach(
            room_area_sqft=250.0,
            ceiling_height_ft=9.0,
            required_total_ach=12.0,
            required_oa_ach=2.0,
            target_delta_p_pa=-5.0,
        )
        self.assertGreater(fab["required_supply_cfm"], fab["required_return_plus_exhaust_cfm"])
        self.assertLess(aii["required_supply_cfm"], aii["required_return_plus_exhaust_cfm"])

        sch = SuperHealthcareCleanroomKernel.school_egress_and_risk_category(6000.0, 3000.0)
        self.assertEqual(sch["asce7_risk_category"], "III")
        self.assertEqual(sch["seismic_importance_ie"], 1.25)

        sab = SuperAcousticsNoiseKernel.sabine_reverberation_time(9000.0, 900.0)
        self.assertTrue(sab["meets_ansi_s12_60"])

        eq = ZeroTrustVerificationKernel.verify_static_equilibrium(
            [(10.0, -25.0, 0.0), (-10.0, 25.0, 0.0)], [(0.0, 0.0, 120.0), (0.0, 0.0, -120.0)]
        )
        self.assertTrue(eq["in_equilibrium"])

        kcl = ZeroTrustVerificationKernel.verify_flow_or_kirchhoff_node([120.0, 80.0], [95.0, 105.0])
        self.assertTrue(kcl["is_conserved"])

        sens = ZeroTrustVerificationKernel.perturbation_monotonicity_audit(
            lambda load: SuperMechPipingKernel.hazen_williams_head_loss(load, 4.026)["head_loss_ft"],
            250.0,
            expected_direction="increasing",
        )
        self.assertTrue(sens["passes_sensitivity"])

        sol = ZeroTrustVerificationKernel.solve_linear_system([[4.0, 1.0], [1.0, 3.0]], [9.0, 7.0])
        self.assertAlmostEqual(sol[0], 1.8181818, places=5)
        self.assertAlmostEqual(sol[1], 1.7272727, places=5)

        self.assertAlmostEqual(UnitCanonicalizer.convert(1.0, "in.wg", "Pa"), 249.0889, places=3)
        self.assertAlmostEqual(UnitCanonicalizer.convert(100.0, "C", "F"), 212.0, places=3)


class TestV2SpatialIFCRouter(unittest.TestCase):
    """Tests 3D Hanan Grid MEP routing across offset/rotated beams, NEC 110.26, sprinklers & port housings."""

    def test_3d_data_hall_mep_routing_with_offset_beams_sprinklers_and_port_breakout(self):
        chiller_housing = OrientedBox3D.from_aabb("CHILLER_01", (0.5, 0.5, 0.0), (2.0, 2.0, 2.4))
        # Rotated steel beam (simulating `-offset` skewed grid!) blocking direct path at z=3.2
        skewed_beam = OrientedBox3D.from_yaw_deg(
            "BEAM_SKEW_01", center=(5.0, 5.0, 3.2), size_xyz=(8.0, 0.6, 0.7), yaw_deg=25.0
        )
        nec_boxes = make_nec_110_26_clearance_zones("MDP_1", (4.0, 1.0, 0.0), (5.0, 1.4, 2.1))
        sprinklers = [
            make_nfpa13_sprinkler_clearance_box(f"SPK_{i}", (3.0 + i * 1.5, 5.0, 3.5))
            for i in range(4)
        ]

        router = HananGrid3DRouter(
            bounds_min=(0.0, 0.0, 0.0),
            bounds_max=(12.0, 12.0, 4.5),
            obstacles=[chiller_housing, skewed_beam, *nec_boxes, *sprinklers],
        )
        # Port 0 sits right ON the Chiller housing top face (2.0, 1.25, 2.4)!
        ports_cw_supply = [(2.0, 1.25, 2.4), (9.5, 8.25, 3.2), (9.5, 3.10, 3.2)]
        res1 = router.route_multi_terminal(
            net_id="CHWS",
            terminals=ports_cw_supply,
            pipe_od=0.168,
            insulation_thickness=0.05,
            clearance=0.05,
            extra_routing_lanes_z=[2.75, 3.95],
        )
        self.assertTrue(res1["ok"], msg=str(res1))
        self.assertEqual(res1["clash_count"], 0)
        # Verify 0.000 mm exact port precision
        endpoint_set = {pt for br in res1["branches"] for pt in (br[0], br[-1])}
        for p in ports_cw_supply:
            min_err = min(math.dist(p, ep) for ep in endpoint_set)
            self.assertLess(min_err, 1e-9)

        # Route a SECOND independent system (CHWR) and verify zero pipe-to-pipe clash!
        ports_cw_return = [(1.25, 2.0, 2.4), (10.2, 8.25, 3.2)]
        res2 = router.route_multi_terminal(
            net_id="CHWR",
            terminals=ports_cw_return,
            pipe_od=0.168,
            insulation_thickness=0.05,
            clearance=0.05,
            extra_routing_lanes_z=[2.75, 3.95],
        )
        self.assertTrue(res2["ok"], msg=str(res2))
        s_segs = [s for s in router.routed_segments if s[0] == "CHWS"]
        r_segs = [s for s in router.routed_segments if s[0] == "CHWR"]
        for _, a0, a1, ra in s_segs:
            for _, b0, b1, rb in r_segs:
                self.assertGreaterEqual(segment_to_segment_distance_3d(a0, a1, b0, b1), ra + rb - 1e-5)

    def test_gravity_slope_and_ifc4_validator(self):
        good = check_gravity_pipe_slope([(0.0, 0.0, 3.0), (10.0, 0.0, 2.85)], min_slope_ratio=0.01)
        bad = check_gravity_pipe_slope([(0.0, 0.0, 3.0), (10.0, 0.0, 2.98)], min_slope_ratio=0.01)
        self.assertTrue(good["passes_slope"])
        self.assertFalse(bad["passes_slope"])

        valid_ifc = """ISO-10303-21;
HEADER;
FILE_DESCRIPTION(('ViewDefinition [ReferenceView_V1.2]'),'2;1');
FILE_NAME('model.ifc','2026-11-28T00:00:00',(''),(''),'','','');
FILE_SCHEMA(('IFC4'));
ENDSEC;
DATA;
#1=IFCPROJECT('0YvctVUKr0kugbFTf53O9L',$,'DC',$,$,$,$,$,$);
#2=IFCSITE('1YvctVUKr0kugbFTf53O9L',$,'Site',$,$,$,$,$,.ELEMENT.,$,$,$,$,$);
#3=IFCBUILDING('2YvctVUKr0kugbFTf53O9L',$,'Bldg',$,$,$,$,$,.ELEMENT.,$,$,$);
#4=IFCBUILDINGSTOREY('3YvctVUKr0kugbFTf53O9L',$,'L1',$,$,$,$,$,.ELEMENT.,0.0);
#6=IFCPRODUCTDEFINITIONSHAPE($,$,());
#5=IFCPIPESEGMENT('4YvctVUKr0kugbFTf53O9L',$,'CW-1',$,$,#4,#6,$,$);
ENDSEC;
END-ISO-10303-21;"""
        v_ok = IFC4PureValidator.validate_ifc_text(valid_ifc)
        self.assertTrue(v_ok["valid"], msg=str(v_ok["errors"]))

        # Verify physical elements missing 3D Representation ($) are caught!
        no_3d_ifc = valid_ifc.replace("#4,#6,$,$", "#4,$,$,$")
        v_no_3d = IFC4PureValidator.validate_ifc_text(no_3d_ifc)
        self.assertFalse(v_no_3d["valid"])
        self.assertEqual(v_no_3d["missing_representation_count"], 1)

        broken_ifc = valid_ifc.replace("#4,#6,$,$", "#999,#6,$,$").replace("IFCBUILDINGSTOREY", "IFCWALL")
        v_bad = IFC4PureValidator.validate_ifc_text(broken_ifc)
        self.assertFalse(v_bad["valid"])
        self.assertGreaterEqual(len(v_bad["errors"]), 2)

        # Verify pure-stdlib `crop_png_region` across PNG scanline filters (Sub/Up/Paeth)
        import struct
        import zlib
        from spatial_ifc_engine import crop_png_region

        def _make_test_png(path: str):
            w, h, bpp = 8, 6, 4
            scan = bytearray()
            prev = bytearray(w * bpp)
            for r in range(h):
                raw_row = bytearray(((r * 31 + c * 17 + k * 7) & 0xFF) for c in range(w) for k in range(bpp))
                ftype = r % 5  # exercises filters 0, 1, 2, 3, 4!
                enc = bytearray([ftype])
                for i in range(w * bpp):
                    a = raw_row[i - bpp] if i >= bpp else 0
                    b = prev[i]
                    c = prev[i - bpp] if i >= bpp else 0
                    if ftype == 0:
                        enc.append(raw_row[i])
                    elif ftype == 1:
                        enc.append((raw_row[i] - a) & 0xFF)
                    elif ftype == 2:
                        enc.append((raw_row[i] - b) & 0xFF)
                    elif ftype == 3:
                        enc.append((raw_row[i] - ((a + b) >> 1)) & 0xFF)
                    else:
                        p = a + b - c
                        pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                        pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                        enc.append((raw_row[i] - pr) & 0xFF)
                scan.extend(enc)
                prev = raw_row

            def _ck(ct: bytes, d: bytes) -> bytes:
                return struct.pack(">I", len(d)) + ct + d + struct.pack(">I", zlib.crc32(ct + d) & 0xFFFFFFFF)

            ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
            with open(path, "wb") as fp:
                fp.write(b"\x89PNG\r\n\x1a\n" + _ck(b"IHDR", ihdr) + _ck(b"IDAT", zlib.compress(bytes(scan))) + _ck(b"IEND", b""))

        with tempfile.TemporaryDirectory() as tmpd:
            src_p = os.path.join(tmpd, "src.png")
            dst_p = os.path.join(tmpd, "crop.png")
            _make_test_png(src_p)
            info = crop_png_region(src_p, dst_p, 0.25, 0.0, 0.75, 0.5)
            self.assertEqual(info["dst_size"], (4, 3))
            self.assertTrue(os.path.isfile(dst_p))
            self.assertEqual(open(dst_p, "rb").read(8), b"\x89PNG\r\n\x1a\n")


class TestV2ServeHarnessAndKitCompliance(unittest.TestCase):
    """Tests Pre-Flight Scanner, Auto-Audit (<f>/CSI/IFC), Snapshot Rollback & Kit Rules."""

    def test_smoke_and_mcp_trivial_fast_path_detection(self):
        smoke_prompt = (
            "Create a file named `hello.txt` in the current working directory (`/app`)"
            " whose entire content is the single line:\n\nHELLO\n\nDo not create any"
            " other files. When the file exists, reply with the word done and stop."
        )
        mcp_prompt = (
            "The task's MCP server `apps` has a tool named `secret_word`. Call it, then"
            " create a file named `mcp.txt` in the current working directory (`/app`)"
            " whose entire content is the single word the tool returns. Do not create"
            " any other files."
        )
        real_task = (
            "Design the medium-voltage 15 kV underground duct bank for the 24 MW data center"
            " campus across 14 sheets, producing output/submission.zip with Neher-McGrath"
            " thermal calculations, pulling tension tables, and constraint_register.xlsx."
        )
        self.assertTrue(serve.is_trivial_task(smoke_prompt))
        self.assertTrue(serve.is_trivial_task(mcp_prompt))
        self.assertFalse(serve.is_trivial_task(real_task))

    def test_auto_audit_formula_xlsx_and_division26_bracket_detection(self):
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = pathlib.Path(tmp) / "output"
            out_dir.mkdir()

            # Build a genuine minimal OpenXML .xlsx where formula cells have <f> WITHOUT <v>,
            # and workbook.xml.rels maps rId2 -> worksheets/sheet4.xml ("Constraint_Register")!
            xlsx_path = out_dir / "constraint_register.xlsx"
            with zipfile.ZipFile(xlsx_path, "w") as zf:
                zf.writestr(
                    "xl/workbook.xml",
                    '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
                    'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
                    '<sheets><sheet name="Constraint_Register" sheetId="4" r:id="rId2"/></sheets></workbook>',
                )
                zf.writestr(
                    "xl/_rels/workbook.xml.rels",
                    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                    '<Relationship Id="rId2" Type="worksheet" Target="worksheets/sheet4.xml"/></Relationships>',
                )
                rows_xml = [
                    '<row r="1"><c r="A1" t="inlineStr"><is><t>id</t></is></c>'
                    '<c r="B1" t="inlineStr"><is><t>doc</t></is></c>'
                    '<c r="C1" t="inlineStr"><is><t>value</t></is></c>'
                    '<c r="D1" t="inlineStr"><is><t>unit</t></is></c></row>'
                ]
                for i in range(2, 16):
                    val_cell = (
                        f'<c r="C{i}"><f>10*{i}</f></c>'
                        if i == 2
                        else f'<c r="C{i}"><v>{20 + i * 3}</v></c>'
                    )
                    rows_xml.append(
                        f'<row r="{i}"><c r="A{i}" t="inlineStr"><is><t>R-{i}</t></is></c>'
                        f'<c r="B{i}" t="inlineStr"><is><t>NEC 2023 Art 215.{i}</t></is></c>'
                        f'{val_cell}'
                        f'<c r="D{i}" t="inlineStr"><is><t>A</t></is></c></row>'
                    )
                zf.writestr(
                    "xl/worksheets/sheet4.xml",
                    '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
                    f'<sheetData>{"".join(rows_xml)}</sheetData></worksheet>',
                )

            proc = subprocess.run(
                [sys.executable, "-c", serve.AUTO_AUDIT_PY],
                cwd=tmp,
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertNotIn("[AUTO-AUDIT FAIL]", proc.stdout, msg=proc.stdout)
            self.assertIn("Constraint_Register", proc.stdout)
            self.assertIn("formulas=1", proc.stdout)

            # Now write a Division 26 spec .docx with unresolved "[Copper] [Aluminum]" brackets
            bad_docx = out_dir / "Div26_Spec.docx"
            with zipfile.ZipFile(bad_docx, "w") as dz:
                body_txt = "SECTION 26 05 19 - LOW-VOLTAGE CONDUCTORS. Conductors shall be [Copper] [Aluminum] rated 600V. " * 8
                dz.writestr(
                    "word/document.xml",
                    '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                    f"<w:body><w:p><w:r><w:t>{body_txt}</w:t></w:r></w:p></w:body></w:document>",
                )
            proc2 = subprocess.run(
                [sys.executable, "-c", serve.AUTO_AUDIT_PY],
                cwd=tmp,
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertIn("[AUTO-AUDIT FAIL]", proc2.stdout)
            self.assertIn("[Copper] [Aluminum]", proc2.stdout)

    def test_blind_verifier_omits_plan_and_rolls_back_corrupted_fix_round(self):
        class FakeSession:
            def __init__(self, workdir: str):
                self.instruction = (
                    "Complete full structural calculation package in output/calc.md with design tables"
                    " across all 6 stories per ASCE 7-16 and ACI 318-19, citing all addenda." * 3
                )
                self.workdir = workdir
                self.mcp_servers = []
                self.final_message = ""
                self.cancelled = asyncio.Event()
                self.logs = []

            def time_left(self):
                return 3600.0

            async def log(self, text: str):
                self.logs.append(text)

            async def write_file(self, path: str, content: str):
                return len(content)

            async def exec(self, command: str, timeout_sec: int = 120):
                import shlex
                env = dict(os.environ, AGY_PLE_DIR=self._snap_dir)
                if command.startswith("python3 "):
                    argv = [sys.executable] + shlex.split(command[len("python3 ") :])
                    p = subprocess.run(
                        argv, cwd=self.workdir, env=env, capture_output=True, text=True
                    )
                else:
                    p = subprocess.run(
                        command, shell=True, cwd=self.workdir, env=env, capture_output=True, text=True
                    )
                return {"exit_code": p.returncode, "output": p.stdout + p.stderr}

        with tempfile.TemporaryDirectory() as work_tmp, tempfile.TemporaryDirectory() as snap_tmp:
            sess = FakeSession(work_tmp)
            sess._snap_dir = snap_tmp
            out_md = pathlib.Path(work_tmp) / "output" / "design_basis.md"
            out_md.parent.mkdir()

            captured_verifier_prompts = []
            call_idx = {"n": 0}

            async def fake_agent(session, messages, tools, until, final=False, mcp_state=None, effort=None):
                call_idx["n"] += 1
                sys_prompt = messages[0]["content"]
                user_prompt = messages[1]["content"]
                if "Principal Physical-Engineering Planner" in sys_prompt:
                    return "SECRET_PLANNER_MARKER_XYZ: Step 1 do X"
                if "Blind Corpus-Direct Engineer-of-Record" in sys_prompt:
                    captured_verifier_prompts.append(user_prompt)
                    return "1. Recheck roof drift." if len(captured_verifier_prompts) == 1 else "PASS"
                # Worker Round 0 writes a clean valid 1500-char Markdown report with table
                if call_idx["n"] == 2:
                    good_md = "# Structural Design Basis\n\n| Member | DCR |\n|---|---|\n| B-1 | 0.82 |\n\n" + ("Verified per ACI 318-19 Section 22.6. " * 40)
                    out_md.write_text(good_md, encoding="utf-8")
                    session.final_message = "Round 0 clean summary"
                    return "Round 0 clean summary"
                # Worker Fix Round 1 accidentally corrupts `design_basis.md` into a tiny 10-char stub!
                out_md.write_text("corrupted", encoding="utf-8")
                session.final_message = "Corrupted round 1 summary"
                return "Corrupted round 1 summary"

            orig_agent = serve.agent
            serve.agent = fake_agent
            try:
                final_ans = asyncio.run(serve.solve(sess))
            finally:
                serve.agent = orig_agent

            # 1. Confirm Blind Verifier NEVER saw Planner's `SECRET_PLANNER_MARKER_XYZ`!
            self.assertGreaterEqual(len(captured_verifier_prompts), 1)
            for vp in captured_verifier_prompts:
                self.assertNotIn("SECRET_PLANNER_MARKER_XYZ", vp)
            # 2. Confirm Atomic Snapshot Rollback restored the clean 1500+ char Round 0 file!
            restored_txt = out_md.read_text(encoding="utf-8")
            self.assertGreater(len(restored_txt), 1200)
            self.assertEqual(final_ans, "Round 0 clean summary")

    def test_official_ple_kit_spec_keys_and_lf_compliance(self):
        # 1. Check submission.yaml format & required keys
        sub_path = HARNESS_DIR / "submission.yaml"
        sub_bytes = sub_path.read_bytes()
        self.assertNotIn(b"\x00", sub_bytes)

        # 2. Scan ALL harness source files with the exact `kit/check.py` KEY_RE secret detector
        key_re = serve.re.compile(
            rb"(?<![A-Za-z0-9])(?:(?P<prefix>sk-(?:ant-|proj-)?|AIza|gh[pousr]_|hf_|xox[baprs]-)"
            rb"(?P<body>[A-Za-z0-9_-]{20,4000})|-----BEGIN [A-Z ]{0,64}PRIVATE KEY-----)"
        )
        for fname in (
            "submission.yaml",
            "requirements.txt",
            "serve.py",
            "taskbridge.py",
            "engineering_kernel.py",
            "spatial_ifc_engine.py",
        ):
            fp = HARNESS_DIR / fname
            self.assertTrue(fp.is_file(), msg=f"Missing {fname}")
            raw = fp.read_bytes()
            for m in key_re.finditer(raw):
                body = m.group("body")
                is_secret = body is None or bool(
                    serve.re.search(rb"[A-Z]", body)
                    and serve.re.search(rb"[a-z]", body)
                    and serve.re.search(rb"[0-9]", body)
                )
                self.assertFalse(is_secret, msg=f"Secret key pattern matched in {fname}")

    def test_advanced_asce7_sdi_ductbank_crane_solvers(self):
        from engineering_kernel import (
            SuperStructuralKernel,
            SuperElectricalKernel,
            SuperConstructionEconomicsKernel,
        )

        # 1. ASCE 7-22 Diaphragm & Collector bounds check
        d_res = SuperStructuralKernel.asce7_diaphragm_design(
            w_px_kips=100.0, F_i_sum_kips=50.0, w_i_sum_kips=120.0, S_ds=1.0
        )
        self.assertEqual(d_res["governing_bound"], "max_0.40_Sds")
        self.assertEqual(d_res["f_px_governing_kips"], 40.0)
        self.assertEqual(d_res["collector_amplified_omega0_kips"], 40.0)

        # 2. SDI Steel Roof Deck uplift & interaction check
        sdi_res = SuperStructuralKernel.sdi_steel_roof_deck_design(
            span_ft=6.0, gage=20, dead_load_psf=10.0, wind_uplift_psf=35.0
        )
        self.assertTrue(sdi_res["is_adequate"])
        self.assertGreater(sdi_res["net_uplift_lrfd_psf"], 0.0)

        # 3. MV Underground Cable Pulling tension & SWBP simulation
        segs = [
            {"type": "straight", "length_ft": 200.0},
            {"type": "bend", "angle_deg": 90.0, "radius_ft": 3.0},
            {"type": "straight", "length_ft": 150.0},
        ]
        mv_res = SuperElectricalKernel.mv_ductbank_pulling_tension_and_swbp(
            cable_weight_lb_ft=2.5, segments=segs
        )
        self.assertTrue(mv_res["is_adequate"])
        self.assertEqual(mv_res["recommended_pull_direction"], "Reverse (B->A)")

        # 4. Neher-McGrath underground ampacity thermal derating
        nm_res = SuperElectricalKernel.neher_mcgrath_underground_ampacity(
            base_free_air_ampacity=400.0, num_conductors=3
        )
        self.assertGreater(nm_res["allowable_underground_ampacity_a"], 0.0)

        # 5. Crane Erection capacity and ground bearing pressure check
        crane_res = SuperConstructionEconomicsKernel.crane_erection_capacity_and_bearing(
            working_radius_ft=45.0,
            boom_length_ft=80.0,
            lifted_object_weight_lbs=12000.0,
        )
        self.assertTrue(crane_res["overall_lift_plan_valid"])
        self.assertFalse(crane_res["is_critical_lift"])

    def test_engineering_database_catalogs(self):
        from engineering_database import eng_db

        w14 = eng_db.get_steel_shape("W14x90")
        self.assertIsNotNone(w14)
        self.assertEqual(w14["depth_in"], 14.0)
        self.assertEqual(w14["area_in2"], 26.5)

        deck = eng_db.get_sdi_deck(20)
        self.assertIsNotNone(deck)
        self.assertEqual(deck["thickness_in"], 0.0358)

        cond = eng_db.get_conduit(4.0)
        self.assertIsNotNone(cond)
        self.assertEqual(cond["od_in"], 4.5)
        self.assertEqual(cond["fill_40_pct_area_in2"], 5.022)




if __name__ == "__main__":
    unittest.main()
