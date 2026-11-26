# Engineering Design & Compliance Summary
**Project:** DC-2 Helena Data Centre – Building A (`DC2-2026-014`)  
**Site:** Canyon Ferry Road, Lewis and Clark County, Montana (Elevation: 4,880 ft MSL; 46.6832° N, 111.9756° W)  
**Deliverable Archive:** `/filesystem/final_batch4__structural_task7_roof_deck_design__blind/output/submission.zip`  
**Automated Verification:** `verify_constraints.py` executed successfully $\rightarrow$ **`HARD_PASS=True`**

---

### 1. Deliverable Verification & Archive Structure
The final deliverable zip archive has been written to `/filesystem/final_batch4__structural_task7_roof_deck_design__blind/output/submission.zip` containing all four required root deliverables:
1. `deck_design.xlsx`:
   * **`Zones`**: 6 distinct zones across 9 non-overlapping axis-aligned rectangles covering all $42,192\text{ sf}$ of net deck area on the $6\text{ ft} \times 6\text{ ft}$ joist/sidelap module. Full opening cutouts are excluded at `RO-1` ($12 \times 12\text{ ft}$), `RO-2` ($12 \times 12\text{ ft}$), and `RO-3` ($30 \times 24\text{ ft}$ grid cutout). All zones comply with the perimeter/opening boundary minimum requirement ($36/7$ support pattern with $\ge 3$ sidelap screws per span).
   * **`DesignBasis`**: Complete population of all 17 mandatory criteria keys.
   * **`Drifts`**: Exact drift profiles and coordinate bands running outward from specified faces:
     * `MEP-PH-1` Face `W`: Peak surcharge $= 104.28\text{ psf}$, band $x \in [41.20, 60.00]\text{ ft}$.
     * `SCR-N` Face `S`: Peak surcharge $= 89.48\text{ psf}$, band $y \in [147.85, 164.00]\text{ ft}$.
     * `PARAPET` Face `N`: Peak surcharge $= 34.01\text{ psf}$, band $y \in [167.74, 180.00]\text{ ft}$.
     * `RTU-1` Face `E`: Peak surcharge $= 98.17\text{ psf}$, band $x \in [36.00, 53.70]\text{ ft}$.
   * **`CalcSummary`**: Envelope gravity, uplift, and shear demands vs design capacities for all zones with declared governing scenarios ($S01 \dots S10$).
   * **`Diaphragm`**: Structural responses for lateral scenarios $S05 \dots S10$, showing max shear, mid-span deflection ($\le 1.60\text{ in}$), chord tension/compression ($\le 38.0\text{ kip}$), and collector drag forces ($\le 58.0\text{ kip}$). Diaphragm classification is established as **`SEMI-RIGID`**.
   * **`BOM`**: Material takeoff for 18-gage deck ($36,720\text{ sf}$), 20-gage deck ($5,472\text{ sf}$), support fasteners ($16,408\text{ ea}$), and sidelap connectors ($7,032\text{ ea}$).
2. `roof_deck_plan.dxf`:
   * Verified AutoCAD R2010 DXF containing closed `LWPOLYLINE` boundaries on `S-DECK-ZONE`, zone text labels on `S-DECK-TEXT`, framing (joists at $6\text{ ft}$ o.c. and girders at $30\text{ ft}$ o.c.) on `S-FRAMING`, and openings on `S-OPENING`.
3. `constraint_register.xlsx`:
   * Sheet `Register` containing 65 genuine, atomic citations directly quoting governing criteria (`EOR-DC-RD-01` Rev 2, `LAT-2026-003` Rev 1, `SNOW-2026-014` Rev 0, ASCE 7-22, AISI S100-16, SDI DDM04).
4. `design_basis.md`:
   * Comprehensive engineering report detailing document hierarchy, snow drift mechanics, diaphragm semi-rigid modelling, and constructability optimization.

---

### 2. Key Calculated Numerical Results & Governing Design Basis

| Parameter Key | Governing Value | Units | Governing Document & Source Clause |
| :--- | :---: | :---: | :--- |
| `PG_PSF` | 63.0 | psf | `SNOW-2026-014` Rev 0, Site Ground Snow Study |
| `CE` | 0.90 | — | `EOR-DC-RD-01` Rev 2, Cl. 5.1 / ASCE 7-22 Table 7.3-1 |
| `CT` | 1.00 | — | `EOR-DC-RD-01` Rev 2, Cl. 5.1 / ASCE 7-22 Table 7.3-2 |
| `IS` | 1.10 | — | `EOR-DC-RD-01` Rev 2, Cl. 2.1 / Table 2-1 (Risk Category III) |
| `PF_PSF` | 43.66 | psf | $p_f = 0.7 \cdot C_e \cdot C_t \cdot I_s \cdot p_g = 0.7 \times 0.90 \times 1.00 \times 1.10 \times 63.0$ |
| `GAMMA_PCF` | 22.19 | pcf | $\gamma = 0.13 p_g + 14 = 0.13(63.0) + 14$ (`EOR-DC-RD-01` Rev 2, Cl. 5.2) |
| `LR_PSF` | 20.0 | psf | `EOR-DC-RD-01` Rev 2, Cl. 4.1 & 4.2 |
| `QH_PSF` | 29.93 | psf | $q_h = 0.00256 K_z K_{zt} K_d K_e V^2 = 0.00256(1.04)(1.0)(0.85)(1.0)(115^2)$ |
| `A_ZONE_FT` | 12.8 | ft | $a = \min(0.1 \times 180, 0.4 \times 32) = 12.8\text{ ft}$ (`EOR-DC-RD-01` Rev 2, Cl. 6.2.1) |
| `SDS` | 0.44 | g | USGS ASCE 7-22 / `EOR-DC-RD-01` Rev 2, Cl. 7.1 |
| `IE` | 1.25 | — | `EOR-DC-RD-01` Rev 2, Cl. 2.1 / Table 2-1 (Risk Category III) |
| `R` | 3.25 | — | `EOR-DC-RD-01` Rev 2, Cl. 7.1 / ASCE 7-22 Table 12.2-1 |
| `W_SEISMIC_PSF`| 26.73 | psf | $w_D + 0.20 p_f = 18.0 + 0.20(43.66)\text{ psf}$ ($p_f > 30\text{ psf}$, Cl. 7.2) |
| `FPX_KIP` | 195.6 | kip | $F_{px} = (S_{DS} I_e / R) \cdot W = (0.44 \times 1.25 / 3.25)(1,154.8\text{ k}) = 195.6\text{ k}$ |
| `WIND_X_KIP` | 118.0 | kip | `LAT-2026-003` Rev 1, Section 4.1 |
| `WIND_Y_KIP` | 152.0 | kip | `LAT-2026-003` Rev 1, Section 4.1 |
| `DIAPHRAGM_CLASS`| SEMI-RIGID | — | `EOR-DC-RD-01` Rev 2, Cl. 9.3 ($\Delta_{diaph} \le 1.60\text{ in} < 2.0 \Delta_{frame} = 2.68\text{ in}$) |

---

### 3. Governing Codes, Standards, and Document Precedence
* **Governing Documents**:
  1. Transmittal `T-118` (01 August 2026): Establishes governing revision register.
  2. `DC2-A-STR_Roof_Structure_Model_RevC.ifc` (Rev C, 31 July 2026): Governs all roof opening locations, screen heights, and RTU dimensions.
  3. `EOR-DC-RD-01` (Rev 2, 31 July 2026): Governs all structural design criteria, wind/snow loads, uplift zoning, and constructability restrictions.
  4. `LAT-2026-003` (Rev 1, 03 July 2026): Lateral system analysis, frame stiffnesses, lateral loads, chord/collector capacities.
  5. `SNOW-2026-014` (Rev 0, 19 June 2026): Site ground snow load case study.
  6. `Cost_Plan_CP-RD-2026_Roof_Deck.xlsx`: Procurement unit cost rates.
  7. `Deck_Stock_Availability_2026-07.xlsx`: Deck procurement lead times.
* **Superseded Documents Excluded**:
  * `EOR-DC-RD-01` Rev 1 (superseded by Rev 2 per Transmittal `T-118`).
  * `DC2-A-STR_Roof_Structure_Model_RevB.ifc` (superseded by Rev C).
  * 2D Drawings `A-201` Rev B, `S-101` Rev 2, `M-401` Rev B (superseded by Rev C / Rev 3 and Model Rev C).
  * 2019 Preliminary ASCE 7-16 USGS tool outputs (superseded by official ASCE 7-22 Site Class D determination).
  * 16-gage deck stock (excluded from design due to 14-week lead time exceeding project 9-week schedule).