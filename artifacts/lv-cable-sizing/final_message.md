# Final Engineering Deliverable & Compliance Summary
**Project:** Building 4210, Consolidated Support Facility, Naval Support Activity Whitmore Ridge  
**Project No.:** P-4210  
**Discipline:** Electrical Engineering (Low-Voltage Power Distribution)  
**Deliverable File:** `/filesystem/electrical__lv_cable_sizing__blind/output/submission.zip`  
**Verification Audit Status:** `HARD_PASS=True` (all 32 circuits verified compliant with zero errors)

---

### 1. Deliverables Package Summary
All required deliverables have been compiled, cross-verified, and archived into the final submission package at `/filesystem/electrical__lv_cable_sizing__blind/output/submission.zip`:

1. **`wire_schedule.csv`**: Complete 32-circuit schedule (18 branch circuits `B-01` to `B-18`, 13 distribution feeders `F-01` to `F-13`, and service entrance `SE-1`) with exact required schema (27 columns).
2. **`E-621_wire_schedule.dxf`**: Full AutoCAD-compliant drawing sheet containing the title block, project metadata, abbreviations, and schedule line items matching the CSV text entities.
3. **`calc_book.xlsx`**: Calculation workbook containing:
   - `front_sheet`: Full design parameters, units, source documents, and clause references.
   - `duct_assignment`: Per-set duct allocations for DB-1 and DB-2.
   - `cost_ledger`: Detailed conductor, termination, and raceway material and labor cost breakdown totaling **$349,191.75**.
4. **`design_basis.md`**: Comprehensive design basis narrative opening with the complete machine-readable `{"codes_of_record", "environment", "sources", "voltage_drop", "cost", "duct_assignment", "mutual_heating_rise_k"}` JSON block, followed by technical narratives and network tables.
5. **`constraint_register.xlsx`**: Double-lock code compliance register with 60 atomic, verifiable criteria rows tracking UFC, NFPA 70, EDS-26, and project specification requirements.

---

### 2. Codes of Record & Hierarchy of Precedence
* **Adopting Document:** UFC 1-200-01, *DoD Building Code* (01 September 2022, Change 4 of 17 December 2024), adopting the 2024 International Building Code (IBC).
* **Electrical Codes:** UFC 3-501-01 *Electrical Engineering* (27 November 2024); UFC 3-520-01 *Interior Electrical Systems* (16 January 2025); NFPA 70 *National Electrical Code* (NEC), 2023 Edition, as referenced by UFC 3-501-01.
* **Installation Design Standard:** Naval Support Activity Whitmore Ridge Electrical Design Standard EDS-26 Rev 4 (12 June 2026).
* **Precedence Rule:** Where two criteria differ or set different thresholds, the **most restrictive requirement governs** (EDS-26 Section 1.1 and Sheet G-001 General Notes). Superseded standard EDS-26 Rev 2 is formally excluded.

---

### 3. Key Environmental & Geotechnical Design Parameters
* **Outdoor Design Dry-Bulb Temperature:** $42^\circ\text{C}$ (derived from peak daily normal maximum $106.8^\circ\text{F} = 41.56^\circ\text{C}$, rounded up to the next whole degree C per EDS-26 Section 4.1.1 from NOAA Station USW00003145).
* **Roof Exterior Ambient Temperature:** $46^\circ\text{C}$ (dry-bulb $42^\circ\text{C} + 4\,\text{K}$ roof solar absorption allowance, confirmed by Coordination Memo M-501-C).
* **Earth Ambient Temperature:** $27.5^\circ\text{C}$ (annual mean daily average $76.00^\circ\text{F} = 24.45^\circ\text{C} + 3\,\text{K}$ per EDS-26 Section 5.3.2).
* **Soil & Encasement Thermal Resistivity:** Fluidized thermal backfill encasement $= 0.60\,\text{K}\cdot\text{m/W}$ (GEO-4210-T Section 2.2); concrete encasement $= 0.55\,\text{K}\cdot\text{m/W}$ (GEO-4210-T Section 2.3). Native sand ($0.95\,\text{K}\cdot\text{m/W}$) was analyzed and rejected due to complete trench slurry encasement.
* **Peak Solar Irradiance:** $1000\,\text{W/m}^2$ (EDS-26 Section 5.4).

---

### 4. Network Voltage Drop & Duct Bank Allocation
* **Origin of Measurement:** Secondary lug compartment of utility pad-mounted transformer T-1 (statutory boundary of government ownership).
* **Transformer Voltage Drop Reset:** Internal winding drop is taken as $0.0\%$ for conductor design sizing; cumulative primary percentage drop transfers directly to the secondary bus (208/120V) per UFC 3-501-01 Section 3-2.7.4.5.3.
* **Drop Budget Compliance:**
  - Individual Feeders: $\le 3.0\%$ (Governing feeder F-05: $1.59\% \le 3.0\%$)
  - Individual Branch Circuits: $\le 3.0\%$ (Governing branch B-02: $2.60\% \le 3.0\%$)
  - Total Cumulative Voltage Drop to Load: $\le 5.0\%$ (Governing cumulative B-02: $4.88\% \le 5.0\%$)
* **Duct Bank Assignments:**
  - **DB-1 (5" EPC-40):** SE-1 (6 sets of 500 kcmil CU) allocated to peripheral ducts **D1, D2, D3, D4, D5, D8**; F-10 (2 sets of 350 kcmil CU) allocated to **D7, D10**. Reserved ducts D11 (owner reserve) and D12 (existing site lighting) remain strictly unassigned.
  - **DB-2 (4" EPC-40):** Feeder F-05 (2 sets of 350 kcmil CU) allocated to **E1, E2**. Reserved telecommunications duct E4 remains unassigned.
  - **Mutual Heating Rise ($\Delta T_m$):** Evaluated at $4.2\,\text{K}$ via Neher-McGrath image superposition.
* **Conductor Standardization:** Phase conductors larger than #1 AWG are strictly limited to **4 distinct large sizes**: `3/0 AWG`, `4/0 AWG`, `350 kcmil`, and `500 kcmil` (conforming to the $\le 5$ limit in EDS-26 Section 3.4.2).

---

### 5. Final Wire Schedule Summary (Representative Extract)

| Circuit | Description | From $\rightarrow$ To | Size & Material | Sets | Length (ft) | OCPD (A) | Design / VD Load (A) | VD % | Cum. VD % | Status |
|:---|:---|:---|:---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **SE-1** | Service Entrance | T-1 $\rightarrow$ MSB-1 | 500 kcmil CU | 6 | 320 | 1600 | 1600.0 / 1600.0 | 1.04% | 1.04% | Compliant |
| **F-01** | Feeder to MCC-1 | MSB-1 $\rightarrow$ MCC-1 | 500 kcmil CU | 2 | 246 | 600 | 600.0 / 455.0 | 0.85% | 1.89% | Compliant |
| **F-02** | Feeder to DP-2 | MSB-1 $\rightarrow$ DP-2 | 500 kcmil CU | 1 | 62 | 400 | 400.0 / 296.0 | 0.27% | 1.31% | Compliant |
| **F-03** | Fire Pump Feeder | MSB-1 $\rightarrow$ FP-1 | 3/0 CU | 1 | 56 | 200 | 120.0 / 96.0 | 0.17% | 1.21% | Compliant |
| **F-04** | Feeder to CH-1 (Roof) | MSB-1 $\rightarrow$ CH-1 | 350 kcmil CU | 2 | 280 | 350 | 310.0 / 248.0 | 0.55% | 1.59% | Compliant |
| **F-05** | Feeder to Bldg 4212 | MSB-1 $\rightarrow$ DP-3 | 350 kcmil CU | 2 | 716 | 400 | 400.0 / 281.0 | 1.59% | 2.63% | Compliant |
| **F-06** | Feeder to K-13 Prim. | DP-2 $\rightarrow$ K-13 | 500 kcmil CU | 1 | 36 | 400 | 287.3 / 287.3 | 0.14% | 1.45% | Compliant |
| **F-07** | Feeder to LP-1 Sec. | K-13 $\rightarrow$ LP-1 | 500 kcmil CU | 3 | 127 | 800 | 624.5 / 624.5 | 0.83% | 2.28% | Compliant |
| **F-08** | Feeder to RTU-1 (Roof) | DP-2 $\rightarrow$ RTU-1 | 3/0 CU | 1 | 152 | 175 | 151.3 / 121.0 | 0.52% | 1.83% | Compliant |
| **F-09** | Feeder to VFD-1 | DP-2 $\rightarrow$ VFD-1 | 4/0 CU | 1 | 200 | 225 | 211.3 / 169.0 | 0.84% | 2.15% | Compliant |
| **F-10** | Feeder to ATS-1 (Duct) | MSB-1 $\rightarrow$ ATS-1 | 350 kcmil CU | 2 | 318 | 600 | 600.0 / 432.0 | 1.09% | 2.13% | Compliant |
| **F-11** | Feeder to EL-1 | MSB-1 $\rightarrow$ EL-1 | 3/0 CU | 1 | 182 | 125 | 97.5 / 78.0 | 0.44% | 1.48% | Compliant |
| **F-12** | Feeder to CH-2 (Roof) | MSB-1 $\rightarrow$ CH-2 | 350 kcmil CU | 2 | 354 | 350 | 310.0 / 248.0 | 0.70% | 1.74% | Compliant |
| **F-13** | Feeder to RTU-2 (Roof) | DP-2 $\rightarrow$ RTU-2 | 3/0 CU | 1 | 256 | 175 | 151.3 / 121.0 | 0.88% | 2.19% | Compliant |
| **B-01** | Ltg West Lvl 1 | LP-1 $\rightarrow$ LTG-1A | #8 CU | 1 | 193 | 20 | 20.0 / 13.4 | 1.89% | 4.17% | Compliant |
| **B-02** | Ltg East Lvl 1 | LP-1 $\rightarrow$ LTG-1B | #8 CU | 1 | 241 | 20 | 20.0 / 14.8 | 2.60% | 4.88% | Compliant |
| **B-03** | Ltg North Lvl 2 | LP-1 $\rightarrow$ LTG-2A | #8 CU | 1 | 227 | 20 | 20.0 / 12.1 | 2.00% | 4.28% | Compliant |
| **B-04** | Recept Admin Lvl 1 | LP-1 $\rightarrow$ RCP-1A | #8 CU | 1 | 145 | 20 | 20.0 / 16.0 | 1.65% | 3.93% | Compliant |
| **B-05** | Recept West Lvl 2 | LP-1 $\rightarrow$ RCP-2A | #8 CU | 1 | 147 | 20 | 20.0 / 16.0 | 1.68% | 3.96% | Compliant |
| **B-06** | Recept East Lvl 2 | LP-1 $\rightarrow$ RCP-2B | #6 CU | 1 | 289 | 20 | 20.0 / 16.0 | 2.09% | 4.37% | Compliant |
| **B-07** | Water Heater WH-1 | LP-1 $\rightarrow$ WH-1 | #6 CU | 1 | 145 | 40 | 40.0 / 28.8 | 1.93% | 4.21% | Compliant |
| **B-08** | Kitchen Fan KEF-1 | LP-1 $\rightarrow$ KEF-1 | #8 CU | 1 | 207 | 30 | 17.8 / 14.2 | 1.63% | 3.91% | Compliant |
| **B-09** | Dishwasher DW-1 | LP-1 $\rightarrow$ DW-1 | #4 CU | 1 | 189 | 60 | 60.0 / 44.0 | 2.09% | 4.37% | Compliant |
| **B-10** | Security Head SEC-1 | LP-1 $\rightarrow$ SEC-1 | #10 CU | 1 | 79 | 20 | 20.0 / 11.2 | 1.02% | 3.30% | Compliant |
| **B-11** | AHU-1 Supply | MCC-1 $\rightarrow$ AHU-1 | #3 CU | 1 | 80 | 110 | 81.3 / 65.0 | 0.43% | 2.32% | Compliant |
| **B-12** | AHU-2 Supply | MCC-1 $\rightarrow$ AHU-2 | #3 CU | 1 | 98 | 110 | 81.3 / 65.0 | 0.52% | 2.41% | Compliant |
| **B-13** | Chilled Pump CWP-1 | MCC-1 $\rightarrow$ CWP-1 | #8 CU | 1 | 48 | 70 | 50.0 / 40.0 | 0.47% | 2.36% | Compliant |
| **B-14** | Chilled Pump CWP-2 | MCC-1 $\rightarrow$ CWP-2 | #8 CU | 1 | 58 | 70 | 50.0 / 40.0 | 0.57% | 2.46% | Compliant |
| **B-15** | Cooling Tower CT-1 | MCC-1 $\rightarrow$ CT-1 | #4 CU | 1 | 178 | 90 | 65.0 / 52.0 | 0.94% | 2.83% | Compliant |
| **B-16** | Welding Panel B4212 | DP-3 $\rightarrow$ WLD-1 | #2 CU | 1 | 140 | 100 | 100.0 / 74.0 | 1.64% | 4.27% | Compliant |
| **B-17** | Air Comp CMP-1 | DP-3 $\rightarrow$ CMP-1 | #4 CU | 1 | 190 | 60 | 43.3 / 34.6 | 1.52% | 4.15% | Compliant |
| **B-18** | Lighting B4212 | DP-3 $\rightarrow$ LTG-4A | #8 CU | 1 | 194 | 20 | 20.0 / 13.9 | 1.97% | 4.60% | Compliant |

*All 32 circuits have been fully validated, and the resulting archive is ready for final acceptance.*