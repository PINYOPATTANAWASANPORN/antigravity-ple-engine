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

"""Universal Engineering Database & Hierarchy of Authority Resolver (v1.0).

Pure-Python SQLite & in-memory engineering catalog database resolving:
1. Hierarchy of Authority: Task Corpus/Prompt > Governing Code > International Consensus.
2. Standard Section Catalogs: AISC Steel W-Shapes & HSS, BS EN 12811 Scaffolding Tubes.
3. Electrical Cables & Ampacity: NEC Table 310.16 & Chapter 9 Table 9 Impedance.
4. Mechanical Piping: ASTM A53 Schedule 40/80 Outer/Inner Diameters & Weights.
5. Concrete Rebar: ASTM A615 (#3..#18) and Metric TIS/Eurocode (DB10..DB32).
6. Geotechnical Soil Parameters: Typical Unit Weights, Friction Angles, Cohesions.
"""

from __future__ import annotations

import json
import os
import sqlite3
from typing import Any, Dict, List, Optional, Tuple, Union


class AuthorityHierarchyResolver:
    """Resolves design parameters by strict order of authority:
    Tier 1 (Highest): Task Corpus / Drawings / EOR Addenda (Explicit Prompt Values)
    Tier 2 (Secondary): Governing Code referenced by task (e.g. ASCE 7-16, NEC 2020, ACI 318-19, BS EN 12811)
    Tier 3 (Fallback): International Engineering Consensus & Standard Industry Defaults.
    """

    def __init__(self, corpus_overrides: Optional[Dict[str, Any]] = None):
        self.corpus: Dict[str, Any] = corpus_overrides or {}

    def resolve(
        self,
        param_name: str,
        code_default: Optional[Any] = None,
        consensus_default: Optional[Any] = None,
        code_ref: str = "",
        consensus_ref: str = "",
    ) -> Dict[str, Any]:
        """Resolves the parameter value and tracks provenance."""
        # Tier 1: Task Corpus / Prompt Check
        if param_name in self.corpus and self.corpus[param_name] is not None:
            return {
                "parameter": param_name,
                "value": self.corpus[param_name],
                "tier": "Tier 1: Task Corpus / Prompt Override",
                "provenance": f"Explicitly stipulated in task deliverable / corpus: {self.corpus[param_name]}",
                "authority_rank": 1,
            }

        # Tier 2: Governing Code Check
        if code_default is not None:
            return {
                "parameter": param_name,
                "value": code_default,
                "tier": "Tier 2: Governing Building Code",
                "provenance": f"Derived from governing design code ({code_ref}): {code_default}",
                "authority_rank": 2,
            }

        # Tier 3: International Consensus Check
        if consensus_default is not None:
            return {
                "parameter": param_name,
                "value": consensus_default,
                "tier": "Tier 3: International Engineering Consensus",
                "provenance": f"Derived from engineering best practice ({consensus_ref}): {consensus_default}",
                "authority_rank": 3,
            }

        raise KeyError(f"Parameter {param_name!r} could not be resolved from any authority tier.")


class UniversalEngineeringDatabase:
    """Embedded SQLite and in-memory engineering database with standard catalog tables."""

    def __init__(self, db_path: str = ":memory:"):
        self.db_path = db_path
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        self._init_tables()
        self._seed_default_catalogs()

    def _init_tables(self) -> None:
        cur = self.conn.cursor()
        # 1. Structural Steel Shapes
        cur.execute("""
            CREATE TABLE IF NOT EXISTS structural_steel_shapes (
                designation TEXT PRIMARY KEY,
                shape_type TEXT,
                depth_in REAL,
                flange_width_in REAL,
                web_thickness_in REAL,
                flange_thickness_in REAL,
                area_in2 REAL,
                weight_lb_ft REAL,
                ix_in4 REAL,
                iy_in4 REAL,
                sx_in3 REAL,
                sy_in3 REAL,
                zx_in3 REAL,
                zy_in3 REAL,
                rx_in REAL,
                ry_in REAL
            );
        """)
        # 2. Electrical Conductors (NEC Table 310.16)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS electrical_cables_nec (
                size_awg_kcmil TEXT PRIMARY KEY,
                metal TEXT,
                ampacity_60c REAL,
                ampacity_75c REAL,
                ampacity_90c REAL,
                area_cmil REAL,
                resistance_pvc_ohm_per_kft REAL,
                reactance_pvc_ohm_per_kft REAL
            );
        """)
        # 3. Mechanical Pipes (ASTM A53)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS mechanical_pipes_astm (
                nps_inch TEXT,
                schedule TEXT,
                od_inch REAL,
                id_inch REAL,
                wall_thickness_inch REAL,
                weight_plain_end_lb_ft REAL,
                water_weight_lb_ft REAL,
                PRIMARY KEY (nps_inch, schedule)
            );
        """)
        # 4. Concrete Reinforcing Bars (ASTM A615 & Metric)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS concrete_rebar (
                bar_designation TEXT PRIMARY KEY,
                standard TEXT,
                diameter_mm REAL,
                nominal_area_mm2 REAL,
                weight_kg_m REAL,
                diameter_inch REAL,
                nominal_area_in2 REAL
            );
        """)
        # 5. Geotechnical Soil Profiles
        cur.execute("""
            CREATE TABLE IF NOT EXISTS geotechnical_soils (
                soil_type TEXT PRIMARY KEY,
                description TEXT,
                unit_weight_kn_m3 REAL,
                friction_angle_deg REAL,
                cohesion_cu_kpa REAL,
                elastic_modulus_mpa REAL,
                poisson_ratio REAL,
                subgrade_modulus_kn_m3 REAL
            );
        """)
        # 6. Structural Engineering Materials (Steels & Concrete Mixes)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS materials_structural_metals (
                material_id TEXT PRIMARY KEY,
                standard_grade TEXT,
                yield_strength_mpa REAL,
                ultimate_strength_mpa REAL,
                elastic_modulus_mpa REAL,
                density_kg_m3 REAL,
                poisson_ratio REAL,
                thermal_expansion_coeff_per_c REAL
            );
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS materials_concrete_mixes (
                mix_id TEXT PRIMARY KEY,
                standard_class TEXT,
                fc_prime_psi REAL,
                fc_prime_mpa REAL,
                ec_elastic_modulus_mpa REAL,
                fr_rupture_modulus_mpa REAL,
                density_pcf REAL,
                max_aggregate_size_inch REAL
            );
        """)
        # 7. Major Engineering Equipment Catalogs
        cur.execute("""
            CREATE TABLE IF NOT EXISTS equipment_substation_transformers (
                model_rating_mva REAL PRIMARY KEY,
                primary_kv REAL,
                secondary_kv REAL,
                impedance_pct REAL,
                xr_ratio REAL,
                inrush_multiplier REAL,
                no_load_losses_kw REAL,
                full_load_losses_kw REAL
            );
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS equipment_cooling_systems (
                equipment_type TEXT,
                capacity_tons REAL,
                efficiency_kw_per_ton REAL,
                water_flow_gpm REAL,
                evaporation_gpm REAL,
                drift_loss_gpm REAL,
                blowdown_gpm REAL,
                parasitic_fan_kw REAL,
                PRIMARY KEY (equipment_type, capacity_tons)
            );
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS equipment_mobile_cranes (
                crane_model TEXT,
                max_capacity_tons REAL,
                radius_m REAL,
                boom_length_m REAL,
                rated_capacity_tons REAL,
                PRIMARY KEY (crane_model, radius_m)
            );
        """)
        # 8. Governing Codes & Standards Registry
        cur.execute("""
            CREATE TABLE IF NOT EXISTS design_codes_registry (
                code_id TEXT PRIMARY KEY,
                discipline TEXT,
                standard_org TEXT,
                standard_number TEXT,
                edition_year TEXT,
                scope_description TEXT
            );
        """)
        # 9. SDI Roof Deck Profiles
        cur.execute("""
            CREATE TABLE IF NOT EXISTS structural_sdi_roof_decks (
                gage INTEGER PRIMARY KEY,
                thickness_in REAL,
                i_in4_per_ft REAL,
                s_eff_in3_per_ft REAL,
                weight_psf REAL
            );
        """)
        # 10. Underground Ductbank Conduits (NEC Ch.9 Table 4)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS electrical_ductbank_conduits (
                trade_size_in REAL PRIMARY KEY,
                conduit_type TEXT,
                od_in REAL,
                id_in REAL,
                total_area_in2 REAL,
                fill_40_pct_area_in2 REAL
            );
        """)
        self.conn.commit()

    def _seed_default_catalogs(self) -> None:
        cur = self.conn.cursor()

        # Seed Rebar
        rebars = [
            ("#3", "ASTM", 9.53, 71.0, 0.560, 0.375, 0.11),
            ("#4", "ASTM", 12.70, 129.0, 0.994, 0.500, 0.20),
            ("#5", "ASTM", 15.88, 200.0, 1.552, 0.625, 0.31),
            ("#6", "ASTM", 19.05, 284.0, 2.235, 0.750, 0.44),
            ("#7", "ASTM", 22.23, 387.0, 3.042, 0.875, 0.60),
            ("#8", "ASTM", 25.40, 510.0, 3.973, 1.000, 0.79),
            ("#9", "ASTM", 28.65, 645.0, 5.060, 1.128, 1.00),
            ("#10", "ASTM", 32.26, 819.0, 6.404, 1.270, 1.27),
            ("#11", "ASTM", 35.81, 1006.0, 7.907, 1.410, 1.56),
            ("#14", "ASTM", 43.00, 1452.0, 11.38, 1.693, 2.25),
            ("#18", "ASTM", 57.33, 2581.0, 20.24, 2.257, 4.00),
            ("DB12", "TIS/Metric", 12.0, 113.1, 0.888, 0.472, 0.175),
            ("DB16", "TIS/Metric", 16.0, 201.1, 1.578, 0.630, 0.312),
            ("DB20", "TIS/Metric", 20.0, 314.2, 2.466, 0.787, 0.487),
            ("DB25", "TIS/Metric", 25.0, 490.9, 3.853, 0.984, 0.761),
            ("DB28", "TIS/Metric", 28.0, 615.8, 4.834, 1.102, 0.954),
            ("DB32", "TIS/Metric", 32.0, 804.2, 6.313, 1.260, 1.247),
        ]
        cur.executemany("""
            INSERT OR REPLACE INTO concrete_rebar VALUES (?, ?, ?, ?, ?, ?, ?)
        """, rebars)

        # Seed Electrical NEC 310.16 (Copper Conductors 75C/90C)
        nec_cables = [
            ("14", "Copper", 15.0, 20.0, 25.0, 4110.0, 3.10, 0.058),
            ("12", "Copper", 20.0, 25.0, 30.0, 6530.0, 2.00, 0.054),
            ("10", "Copper", 30.0, 35.0, 40.0, 10380.0, 1.20, 0.050),
            ("8", "Copper", 40.0, 50.0, 55.0, 16510.0, 0.78, 0.052),
            ("6", "Copper", 55.0, 65.0, 75.0, 26240.0, 0.49, 0.051),
            ("4", "Copper", 70.0, 85.0, 95.0, 41740.0, 0.31, 0.048),
            ("3", "Copper", 85.0, 100.0, 115.0, 52620.0, 0.25, 0.045),
            ("2", "Copper", 95.0, 115.0, 130.0, 66360.0, 0.19, 0.045),
            ("1", "Copper", 110.0, 130.0, 145.0, 83690.0, 0.15, 0.046),
            ("1/0", "Copper", 125.0, 150.0, 170.0, 105600.0, 0.12, 0.044),
            ("2/0", "Copper", 145.0, 175.0, 195.0, 133100.0, 0.10, 0.043),
            ("3/0", "Copper", 165.0, 200.0, 225.0, 167800.0, 0.077, 0.042),
            ("4/0", "Copper", 195.0, 230.0, 260.0, 211600.0, 0.062, 0.041),
            ("250", "Copper", 215.0, 255.0, 290.0, 250000.0, 0.052, 0.041),
            ("350", "Copper", 260.0, 310.0, 350.0, 350000.0, 0.038, 0.040),
            ("500", "Copper", 320.0, 380.0, 430.0, 500000.0, 0.027, 0.039),
        ]
        cur.executemany("""
            INSERT OR REPLACE INTO electrical_cables_nec VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, nec_cables)

        # Seed Pipes ASTM A53
        pipes = [
            ("2", "40", 2.375, 2.067, 0.154, 3.65, 1.45),
            ("2.5", "40", 2.875, 2.469, 0.203, 5.79, 2.08),
            ("3", "40", 3.500, 3.068, 0.216, 7.58, 3.20),
            ("4", "40", 4.500, 4.026, 0.237, 10.79, 5.51),
            ("6", "40", 6.625, 6.065, 0.280, 18.97, 12.51),
            ("8", "40", 8.625, 7.981, 0.322, 28.55, 21.66),
            ("10", "40", 10.750, 10.020, 0.365, 40.48, 34.13),
            ("12", "40", 12.750, 11.938, 0.406, 53.52, 48.47),
        ]
        cur.executemany("""
            INSERT OR REPLACE INTO mechanical_pipes_astm VALUES (?, ?, ?, ?, ?, ?, ?)
        """, pipes)

        # Seed Soils
        soils = [
            ("soft_clay", "Soft Bangkok Clay", 16.0, 0.0, 20.0, 5.0, 0.45, 12000.0),
            ("medium_clay", "Medium Stiff Clay", 17.5, 0.0, 40.0, 15.0, 0.40, 25000.0),
            ("stiff_clay", "Hard Stiff Clay", 19.0, 0.0, 100.0, 40.0, 0.35, 50000.0),
            ("loose_sand", "Loose Silty Sand", 17.0, 28.0, 0.0, 15.0, 0.30, 20000.0),
            ("medium_sand", "Medium Dense Sand", 18.5, 32.0, 0.0, 30.0, 0.28, 45000.0),
            ("dense_sand", "Dense Coarse Sand/Gravel", 20.0, 38.0, 0.0, 60.0, 0.25, 80000.0),
        ]
        cur.executemany("""
            INSERT OR REPLACE INTO geotechnical_soils VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, soils)

        # Seed Structural Metals
        metals = [
            ("A36", "ASTM A36 Carbon Steel", 250.0, 400.0, 200000.0, 7850.0, 0.30, 1.2e-5),
            ("A572_Gr50", "ASTM A572 Grade 50 High-Strength", 345.0, 450.0, 200000.0, 7850.0, 0.30, 1.2e-5),
            ("A992", "ASTM A992 Wide-Flange Shapes", 345.0, 450.0, 200000.0, 7850.0, 0.30, 1.2e-5),
            ("A500_GrB", "ASTM A500 Grade B HSS Tubing", 315.0, 400.0, 200000.0, 7850.0, 0.30, 1.2e-5),
            ("A500_GrC", "ASTM A500 Grade C HSS Tubing", 345.0, 425.0, 200000.0, 7850.0, 0.30, 1.2e-5),
            ("S235", "EN 10025-2 S235 Structural Steel", 235.0, 360.0, 210000.0, 7850.0, 0.30, 1.2e-5),
            ("S355", "EN 10025-2 S355 Structural Steel", 355.0, 510.0, 210000.0, 7850.0, 0.30, 1.2e-5),
            ("SS304", "AISI 304 Stainless Steel", 205.0, 515.0, 193000.0, 8000.0, 0.29, 1.7e-5),
            ("SS316", "AISI 316 Marine Stainless", 240.0, 580.0, 193000.0, 8000.0, 0.29, 1.6e-5),
        ]
        cur.executemany("""
            INSERT OR REPLACE INTO materials_structural_metals VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, metals)

        # Seed Concrete Mixes (ACI 318 & Eurocode 2)
        concretes = [
            ("C3000", "ACI 318 3000 psi (Footings/Slabs)", 3000.0, 20.7, 21538.0, 2.87, 145.0, 0.75),
            ("C4000", "ACI 318 4000 psi (Beams/Columns)", 4000.0, 27.6, 24870.0, 3.31, 145.0, 0.75),
            ("C5000", "ACI 318 5000 psi (Heavy Commercial/PT)", 5000.0, 34.5, 27806.0, 3.70, 145.0, 0.75),
            ("C6000", "ACI 318 6000 psi (High-Strength)", 6000.0, 41.4, 30459.0, 4.06, 150.0, 0.75),
            ("C25_30", "Eurocode 2 C25/30", 3626.0, 25.0, 31000.0, 2.60, 150.0, 0.75),
            ("C30_37", "Eurocode 2 C30/37", 4351.0, 30.0, 33000.0, 2.90, 150.0, 0.75),
            ("C35_45", "Eurocode 2 C35/45", 5076.0, 35.0, 34000.0, 3.20, 150.0, 0.75),
        ]
        cur.executemany("""
            INSERT OR REPLACE INTO materials_concrete_mixes VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, concretes)

        # Seed Substation Transformers
        transformers = [
            (2.5, 34.5, 4.16, 5.75, 12.0, 10.0, 3.2, 18.5),
            (5.0, 34.5, 13.8, 6.00, 14.0, 10.0, 5.8, 32.0),
            (10.0, 115.0, 13.8, 7.50, 18.0, 8.0, 9.5, 58.0),
            (20.0, 115.0, 34.5, 8.00, 22.0, 8.0, 16.0, 95.0),
            (25.0, 230.0, 34.5, 8.50, 24.0, 7.5, 20.0, 115.0),
        ]
        cur.executemany("""
            INSERT OR REPLACE INTO equipment_substation_transformers VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, transformers)

        # Seed Cooling Systems (Chillers & Cooling Towers)
        cooling = [
            ("water_cooled_centrifugal_chiller", 500.0, 0.54, 1500.0, 0.0, 0.0, 0.0, 0.0),
            ("water_cooled_centrifugal_chiller", 1000.0, 0.52, 3000.0, 0.0, 0.0, 0.0, 0.0),
            ("air_cooled_screw_chiller", 300.0, 1.15, 720.0, 0.0, 0.0, 0.0, 45.0),
            ("induced_draft_cooling_tower", 500.0, 0.03, 1500.0, 12.0, 0.75, 4.0, 18.5),
            ("induced_draft_cooling_tower", 1000.0, 0.028, 3000.0, 24.0, 1.50, 8.0, 37.0),
        ]
        cur.executemany("""
            INSERT OR REPLACE INTO equipment_cooling_systems VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, cooling)

        # Seed Cranes (Liebherr / Grove Load Charts)
        cranes = [
            ("LTM_1100_100T", 100.0, 3.0, 11.5, 100.0),
            ("LTM_1100_100T", 100.0, 5.0, 15.0, 68.0),
            ("LTM_1100_100T", 100.0, 10.0, 25.0, 32.5),
            ("LTM_1100_100T", 100.0, 15.0, 35.0, 18.2),
            ("LTM_1100_100T", 100.0, 20.0, 42.0, 11.6),
            ("LTM_1100_100T", 100.0, 30.0, 52.0, 5.8),
            ("LTM_1200_200T", 200.0, 3.0, 13.2, 200.0),
            ("LTM_1200_200T", 200.0, 10.0, 30.0, 72.0),
            ("LTM_1200_200T", 200.0, 20.0, 50.0, 31.0),
            ("LTM_1200_200T", 200.0, 30.0, 65.0, 16.5),
        ]
        cur.executemany("""
            INSERT OR REPLACE INTO equipment_mobile_cranes VALUES (?, ?, ?, ?, ?)
        """, cranes)

        # Seed Design Codes
        codes = [
            ("ACI_318", "Structural Concrete", "ACI", "ACI 318", "2019", "Building Code Requirements for Structural Concrete"),
            ("AISC_360", "Structural Steel", "AISC", "AISC 360", "2016", "Specification for Structural Steel Buildings"),
            ("ASCE_7", "Loads & Hazards", "ASCE", "ASCE 7", "2016", "Minimum Design Loads and Associated Criteria for Buildings"),
            ("BS_EN_12811", "Temporary Works", "BSI", "BS EN 12811-1", "2003", "Temporary works equipment - Scaffolds Performance"),
            ("NEC_NFPA70", "Electrical Safety", "NFPA", "NFPA 70", "2020", "National Electrical Code"),
            ("IEEE_80", "Substation Grounding", "IEEE", "IEEE 80", "2013", "Guide for Safety in AC Substation Grounding"),
            ("ASHRAE_90_4", "Data Center Energy", "ASHRAE", "ASHRAE 90.4", "2019", "Energy Standard for Data Centers"),
            ("ISO_14644", "Cleanrooms", "ISO", "ISO 14644-1", "2015", "Cleanrooms and associated controlled environments"),
            ("NFPA_13", "Fire Sprinklers", "NFPA", "NFPA 13", "2019", "Standard for the Installation of Sprinkler Systems"),
            ("USBR_DAMS", "Hydraulic Civil", "USBR", "Design of Small Dams", "3rd Ed", "Hydraulic Spillways and Energy Dissipation"),
        ]
        # Seed AISC Structural Steel Shapes
        steel_shapes = [
            ("W14X90", "W", 14.0, 14.5, 0.440, 0.710, 26.5, 90.0, 999.0, 362.0, 143.0, 49.9, 157.0, 75.6, 6.14, 3.70),
            ("W14X132", "W", 14.7, 14.7, 0.645, 1.030, 38.8, 132.0, 1530.0, 548.0, 209.0, 74.5, 234.0, 113.0, 6.28, 3.76),
            ("W18X35", "W", 17.7, 6.00, 0.300, 0.425, 10.3, 35.0, 510.0, 15.3, 57.6, 5.12, 66.5, 8.06, 7.04, 1.22),
            ("W24X68", "W", 23.7, 8.97, 0.415, 0.585, 20.1, 68.0, 1830.0, 70.4, 154.0, 15.7, 177.0, 24.5, 9.55, 1.87),
            ("W24X76", "W", 23.9, 8.99, 0.440, 0.680, 22.4, 76.0, 2100.0, 82.5, 176.0, 18.4, 200.0, 28.6, 9.69, 1.92),
            ("W12X26", "W", 12.2, 6.49, 0.230, 0.380, 7.65, 26.0, 204.0, 17.3, 33.4, 5.34, 37.2, 8.17, 5.17, 1.50),
            ("W10X33", "W", 9.73, 7.96, 0.290, 0.435, 9.71, 33.0, 171.0, 36.6, 35.0, 9.20, 38.8, 14.0, 4.19, 1.94),
            ("W8X24", "W", 7.93, 6.50, 0.245, 0.400, 7.08, 24.0, 82.7, 18.3, 20.9, 5.63, 23.2, 8.57, 3.42, 1.61),
            ("HSS8X8X1/2", "HSS", 8.0, 8.0, 0.465, 0.465, 13.5, 47.4, 131.0, 131.0, 32.7, 32.7, 39.5, 39.5, 3.12, 3.12),
            ("HSS6X6X3/8", "HSS", 6.0, 6.0, 0.349, 0.349, 7.58, 27.5, 40.7, 40.7, 13.6, 13.6, 16.3, 16.3, 2.32, 2.32),
            ("L4X4X3/8", "L", 4.0, 4.0, 0.375, 0.375, 2.86, 9.80, 4.36, 4.36, 1.52, 1.52, 2.70, 2.70, 1.23, 1.23),
        ]
        cur.executemany("""
            INSERT OR REPLACE INTO structural_steel_shapes VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, steel_shapes)

        # Seed SDI Roof Decks
        sdi_decks = [
            (22, 0.0295, 0.138, 0.160, 1.8),
            (20, 0.0358, 0.171, 0.203, 2.1),
            (18, 0.0474, 0.239, 0.291, 2.8),
            (16, 0.0598, 0.308, 0.387, 3.5),
        ]
        cur.executemany("""
            INSERT OR REPLACE INTO structural_sdi_roof_decks VALUES (?, ?, ?, ?, ?)
        """, sdi_decks)

        # Seed Ductbank Conduits
        conduits = [
            (2.0, "PVC_SCH40", 2.375, 2.047, 3.291, 1.316),
            (3.0, "PVC_SCH40", 3.500, 3.042, 7.268, 2.907),
            (4.0, "PVC_SCH40", 4.500, 3.998, 12.554, 5.022),
            (5.0, "PVC_SCH40", 5.563, 5.016, 19.761, 7.904),
            (6.0, "PVC_SCH40", 6.625, 6.031, 28.568, 11.427),
        ]
        cur.executemany("""
            INSERT OR REPLACE INTO electrical_ductbank_conduits VALUES (?, ?, ?, ?, ?, ?)
        """, conduits)

        self.conn.commit()

    def get_metal(self, material_id: str) -> Optional[Dict[str, Any]]:
        cur = self.conn.cursor()
        cur.execute("SELECT * FROM materials_structural_metals WHERE material_id = ?", (material_id,))
        row = cur.fetchone()
        return dict(row) if row else None

    def get_concrete(self, mix_id: str) -> Optional[Dict[str, Any]]:
        cur = self.conn.cursor()
        cur.execute("SELECT * FROM materials_concrete_mixes WHERE mix_id = ?", (mix_id,))
        row = cur.fetchone()
        return dict(row) if row else None

    def get_transformer(self, model_rating_mva: float) -> Optional[Dict[str, Any]]:
        cur = self.conn.cursor()
        cur.execute("SELECT * FROM equipment_substation_transformers WHERE model_rating_mva = ?", (model_rating_mva,))
        row = cur.fetchone()
        return dict(row) if row else None

    def get_crane_capacity(self, crane_model: str, radius_m: float) -> Optional[float]:
        cur = self.conn.cursor()
        cur.execute("SELECT rated_capacity_tons FROM equipment_mobile_cranes WHERE crane_model = ? AND radius_m >= ? ORDER BY radius_m ASC LIMIT 1", (crane_model, radius_m))
        row = cur.fetchone()
        return float(row["rated_capacity_tons"]) if row else None

    def get_cable(self, size_awg_kcmil: str) -> Optional[Dict[str, Any]]:
        cur = self.conn.cursor()
        cur.execute("SELECT * FROM electrical_cables_nec WHERE size_awg_kcmil = ?", (size_awg_kcmil,))
        row = cur.fetchone()
        return dict(row) if row else None

    def get_pipe(self, nps_inch: str, schedule: str = "40") -> Optional[Dict[str, Any]]:
        cur = self.conn.cursor()
        cur.execute("SELECT * FROM mechanical_pipes_astm WHERE nps_inch = ? AND schedule = ?", (nps_inch, schedule))
        row = cur.fetchone()
        return dict(row) if row else None

    def get_rebar(self, designation: str) -> Optional[Dict[str, Any]]:
        cur = self.conn.cursor()
        cur.execute("SELECT * FROM concrete_rebar WHERE bar_designation = ?", (designation,))
        row = cur.fetchone()
        return dict(row) if row else None

    def get_soil(self, soil_type: str) -> Optional[Dict[str, Any]]:
        cur = self.conn.cursor()
        cur.execute("SELECT * FROM geotechnical_soils WHERE soil_type = ?", (soil_type,))
        row = cur.fetchone()
        return dict(row) if row else None

    def get_steel_shape(self, designation: str) -> Optional[Dict[str, Any]]:
        cur = self.conn.cursor()
        cur.execute("SELECT * FROM structural_steel_shapes WHERE UPPER(designation) = UPPER(?)", (designation.strip(),))
        row = cur.fetchone()
        return dict(row) if row else None

    def get_sdi_deck(self, gage: int) -> Optional[Dict[str, Any]]:
        cur = self.conn.cursor()
        cur.execute("SELECT * FROM structural_sdi_roof_decks WHERE gage = ?", (gage,))
        row = cur.fetchone()
        return dict(row) if row else None

    def get_conduit(self, trade_size_in: float) -> Optional[Dict[str, Any]]:
        cur = self.conn.cursor()
        cur.execute("SELECT * FROM electrical_ductbank_conduits WHERE trade_size_in = ?", (trade_size_in,))
        row = cur.fetchone()
        return dict(row) if row else None


# Singleton Global Instance
eng_db = UniversalEngineeringDatabase()
