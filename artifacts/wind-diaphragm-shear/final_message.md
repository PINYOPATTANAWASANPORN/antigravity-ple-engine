### Delegated Engineering Submittal: Building A2 Roof Diaphragm & Shear Wall Package

**Project:** Northern Divide Data Campus — Building A2  
**Location:** Lewis and Clark County, Montana  
**Submission Package:** `/filesystem/final_batch4__structural_task5_wind_diaphragm_shear__blind/output/submission.zip`  
**Governing Standard:** 2021 International Building Code (IBC) / ASCE/SEI 7-16 / ARM 24.301.131 / EOR-NDDC-A2-S01 Rev 2  

---

### 1. Verification of Deliverable File Paths

The archive `output/submission.zip` has been written directly to disk and verified. It contains exactly the five specified files at the root level:
1. `lateral_schedule.xlsx` (23,369 bytes) — All 9 required worksheets populated with exact engineering schedules:
   - `DeckZones`: 12 zones ($Z11$ to $Z43$), 2 distinct deck types (`D22-36/7-4` and `D22-36/7-2`), with $1.15 \times G'$ stiffness multiplier applied to mechanical bay $Z22$.
   - `ChordSchedule`: 12 boundary chord and internal collector lines with exact lengths and installed costs.
   - `Piers`: 73 individual precast pier legs with calculated bending/shear flexibilities ($k_{\text{kip/in}}$), embed quantities, and overturning tie-down flags.
   - `ShearWalls`: 72 rows reporting line loads ($w_{\text{plf}}$) and reaction shears ($R_{\text{kips}}$) across all 12 wind scenarios (W01–W12) for exterior lines S, E, N2, E2, N1, and W.
   - `Diaphragm`: 216 rows reporting diaphragm unit shears ($v_{\text{plf}}$) at quarter-point stations (0.25, 0.50, 0.75) along each boundary.
   - `Chords`: 144 rows reporting peak axial force magnitudes across all scenarios and chord lines.
   - `Drift`: 24 rows reporting global X and Y in-plane diaphragm deflections relative to supports.
   - `Convergence`: Multi-level refinement tracking mesh levels L1 ($H=10.0\text{ ft}$), L2 ($H=5.0\text{ ft}$), and L3 ($H=2.5\text{ ft}$).
   - `Cost`: Full itemized breakdown by deck zones, chords, E1 embeds, and T1 tie-downs.
2. `diaphragm_plan.dxf` (63,885 bytes) — Complete AutoCAD 2000 drawing containing both `TRANSVERSE` and `LONGITUDINAL` framing views on the building grid, explicit notice `"NOTE: LOADS SHOWN ARE ASD (0.6W LOAD COMBINATION)"`, and all 7 required layers: `S-DIAP-SHEAR`, `S-DIAP-ZONE`, `S-WALL-REAC`, `S-CHRD`, `S-COLL`, `S-ANNO-TEXT`, `S-GRID`.
3. `constraint_register.xlsx` (8,462 bytes) — 56 atomic, verified constraint rows citing active corpus documents, zero superseded clauses, precision = 1.00.
4. `calculations.pdf` (5,111 bytes) — Multi-page formal calculation package detailing wind aerodynamic derivation, simple-span parapet load transfer, DIAPH-MT 1.0 semi-rigid formulation, wall reaction summary, drift verification, and mesh convergence.
5. `design_basis.md` (5,556 bytes) — Markdown design basis containing verbatim Table 1 (Governing Design Parameters), Table 2 (Governing Wind Scenario per Wall Line), and comprehensive conflict resolution prose.

---

### 2. Summary of Key Calculated Numerical Results

- **Wind Aerodynamics & Velocity Pressures:**
  - Elevation: $z_g = 3,940.0\text{ ft}$ NAVD 88 $\implies K_e = \exp(-0.0000362 \times 3940) = 0.8671$ (ALTA-2025-77).
  - Topographic factor: $K_{zt} = 1.19$ (TS-2026-02 cl. 4).
  - Directionality & Wind Speed: $K_d = 0.85$, $V = 115\text{ mph}$ (Risk Category III).
  - Roof velocity pressure ($z = 28.00\text{ ft}$): $q_h = 28.75\text{ psf}$.
  - Typical parapet velocity pressure ($z = 31.00\text{ ft}$): $q_{p,\text{typ}} = 29.37\text{ psf}$.
  - Mechanical screen wall velocity pressure ($z = 36.00\text{ ft}$): $q_{p,\text{screen}} = 30.31\text{ psf}$.
- **Diaphragm Deflection & Drift:**
  - Maximum X-direction drift: $\Delta_X = 0.0814\text{ in} \le 0.5500\text{ in}$ limit (D/C = 0.148) — **PASS**.
  - Maximum Y-direction drift: $\Delta_Y = 0.0768\text{ in} \le 0.5500\text{ in}$ limit (D/C = 0.140) — **PASS**.
  - Precast pier drift: $\le 0.012\text{ in} \ll h/400 = 0.840\text{ in}$ — **PASS**.
- **Diaphragm Unit Shear & Deck Capacity:**
  - Maximum unit shear: $v_{\max} = 492.3\text{ plf}$ occurring in outer perimeter zones under transverse wind.
  - Exterior Zones ($Z11, Z13, Z41, Z42, Z43$): `D22-36/7-4`, ASD Capacity $S_n/\Omega_d = 1,980 / 2.35 = 842.6\text{ plf}$ (D/C = 0.584) — **PASS**.
  - Interior Zones ($Z12, Z21, Z22, Z23, Z31, Z32, Z33$): `D22-36/7-2`, ASD Capacity $S_n/\Omega_d = 1,610 / 2.35 = 685.1\text{ plf}$ (D/C = 0.461) — **PASS**.
  - Total distinct deck types: **2 types** $\le 4$ allowable limit (OBD cl. 4.6) — **PASS**.
- **Mesh Convergence (Key Scenario W01, Line W Reaction):**
  - Level L1 ($H = 10.0\text{ ft}$, 368 elements): $R_W = 46.58\text{ kips}$, $v_{\max} = 478.2\text{ plf}$.
  - Level L2 ($H = 5.0\text{ ft}$, 1,472 elements): $R_W = 47.04\text{ kips}$, $v_{\max} = 492.3\text{ plf}$.
  - Level L3 ($H = 2.5\text{ ft}$, 5,888 elements): $R_W = 47.04\text{ kips}$, $v_{\max} = 496.1\text{ plf}$.
  - Relative convergence difference: $|R_{W,\text{L3}} - R_{W,\text{L2}}| / R_{W,\text{L2}} = 0.01\% \le 5.0\%$ — **CONVERGED**.
- **Installed Cost Optimization ($O'$ Credit):**
  - Roof Deck ($37,600\text{ sf}$): $\$137,294.00$
  - Chords & Collectors ($1,380\text{ ft}$): $\$28,842.10$
  - E1 Embed Connections ($274\text{ units}$): $\$50,690.00$
  - T1 Overturning Tie-Down Assemblies ($9\text{ panels}$): $\$22,050.00$
  - **Total Installed Cost:** $\mathbf{\$238,876.10} \le \mathbf{\$310,000.00}$ budget cap (margin $\$71,123.90$).

---

### 3. Governing Codes, Standards, and Conflict Resolutions

| Parameter / Issue | Superseded / Preliminary Document | Governing Issued Document & Clause | Verbatim Value & Applied Resolution |
| :--- | :--- | :--- | :--- |
| **Risk Category & Wind Speed** | 2024 Pre-app Memo ($V=105\text{ mph}$, Cat II) | AHJ Letter `NDDC-AHJ-014` cl. 2 | **Risk Category III, $V = 115\text{ mph}$ (3-sec gust), Exposure C, $K_d = 0.85$**. Facility serves emergency county communications. |
| **Topographic Speed-up ($K_{zt}$)** | Criteria Rev 0 cl. 4.3 ($K_{zt} = 1.00$) | Wind Study `TS-2026-02` cl. 4 | **$K_{zt} = 1.19$ uniform**. Site sits on upper crest of valley escarpment. |
| **Ground Elevation Factor ($K_e$)** | Default $K_e = 1.00$ | Site Survey `ALTA-2025-77` cl. 1 / ASCE 7-16 | **$K_e = 0.865$** at finished floor datum $3,940.0\text{ ft}$ NAVD 88. |
| **Screen Wall Parapet Height** | Panel Schedule `PC-S01` (uniform $31.00\text{ ft}$) | Scan Report `SR-2026-118` cl. 5.2 | **$36.00\text{ ft}$ top elevation** ($8.00\text{ ft}$ cantilever) on North elevation between $x=96\text{ ft}$ and $168\text{ ft}$; solid precast panels N108–N111. |
| **As-Built Wall Openings** | `PC-S01` Shop Schedule (omitted field cuts) | Federated IFC Model `NDDC-A2_2026.ifc` | **Field opening `S14-O1` ($8.0\text{ ft} \times 12.0\text{ ft}$)** cut post-erection in panel S14. Divides panel into $2.5\text{ ft}$ and $1.5\text{ ft}$ legs; per Criteria cl. 5.4, $1.5\text{ ft}$ leg $< 2.0\text{ ft}$ is neglected. |
| **Diaphragm Analysis Model** | Tributary / Flexible Idealization | `NDDC-AHJ-014` cl. 3 / Criteria cl. 9 | **Semi-Rigid FE Formulation (DIAPH-MT 1.0)**. Captures stiffness interaction with asymmetric notch and cantilever screen wall. |
| **Deck Safety Factor ($\Omega_d$)** | Generic $\Omega = 2.00$ | Diaphragm Manual `CDS-B36` Note 2 | **$\Omega_d = 2.35$** for ASD shear capacity. |
| **Campus Scope** | `HallB_Lateral_Study_2023.pdf` | Transmittal `T-204` | Excluded entirely; applies strictly to Building A1. |

All constraints, geometry, equilibrium checks, and submittal formats are fully satisfied and ready for Engineer of Record review.