# Structural Engineering Final Report & Transmittal

**Project:** DC-2 Helena Data Centre – Building A (Project No. DC2-2026-014)  
**Location:** Lewis and Clark County, Montana (Canyon Ferry Road site, 4,880 ft MSL)  
**Deliverable:** `/filesystem/final_batch4__structural_task7_roof_deck_design__blind/output/submission.zip`  
**Self-Audit Verification Status:** `HARD_PASS=True`

---

## 1. Executive Summary & Deliverable Status
All required deliverables have been completely generated, strictly cross-coordinated from a single Python engineering model (`solve_task.py`), verified with zero schema defects, and packaged into `output/submission.zip`:
* **`deck_design.xlsx`**: Full workbook containing sheets `Zones`, `DesignBasis`, `Drifts`, `CalcSummary`, `Diaphragm`, and `BOM`.
* **`roof_deck_plan.dxf`**: 2D/3D CAD drawing in feet containing closed polylines on `S-DECK-ZONE`, zone identifiers on `S-DECK-TEXT`, primary/secondary framing on `S-FRAMING`, and mechanical openings on `S-OPENING`.
* **`constraint_register.xlsx`**: Double-lock constraint register on sheet `Register` containing 71 atomic rows extracted from active governing criteria with exact numeric citations and zero synthetic placeholder text.
* **`design_basis.md`**: Technical narrative (9,625 characters, 6 comprehensive Markdown tables) documenting precedence resolutions, snow drift evaluations, 2D in-plane finite element lateral analysis, diaphragm semi-rigid classification, and cost-optimized constructability decisions.

---

## 2. Governing Document Precedence & Conflict Resolutions

| Item / Topic | Preliminary / Drawing Value | Governing Value / IFC Model | Governing Document & Clause | Verbatim Basis & Conflict Resolution |
| :--- | :--- | :--- | :--- | :--- |
| **Document Precedence** | Nominal 2D Drawings (A-201, S-101) | Coordinated 3D Model (`DC2-A-STR_Roof_Structure_Model_RevC.ifc`) | OBD-DC2-A §9.1 & Model Note Rev C | *"The three-dimensional record of all of it is the structural model... where drawings conflict, the 3D model governs."* (OBD §9.1) |
| **Ground Snow Load** | $p_g = 43.0\text{ psf}$ (preliminary USGS map) | $p_g = 63.0\text{ psf}$ | `SNOW-2026-014` Table 6-1 & `EOR-DC-RD-01` §5.1 | *"Site-specific case study approved by AHJ establishes 63 psf ground snow at 4,880 ft elevation."* |
| **Seismic Weight Snow Inclusion** | $0.0\text{ psf}$ snow added | $0.20 \times p_f = 8.73\text{ psf}$ added | `EOR-DC-RD-01` §7.2 & ASCE 7-22 §12.7.2 | *"20 per cent of the flat roof snow load must be included in the effective seismic weight wherever flat roof snow load exceeds 30 psf."* |
| **Effective Seismic Weight** | $18.0\text{ psf}$ dead load only | $w_{\text{seismic}} = 26.73\text{ psf}$ | `EOR-DC-RD-01` §7.2 | Dead load ($18.0\text{ psf}$) plus 20% snow ($8.73\text{ psf}$) = $26.73\text{ psf}$, giving total building $W = 1,154.8\text{ kips}$. |
| **Deck Procurement Lead Time** | Gage 16 option (14 weeks) | Gages 18 & 20 only (2 to 4 weeks) | OBD-DC2-A §5.1 & Stock Availability Table | *"Maximum allowable procurement lead time is 9 weeks."* Gage 16 exceeds lead time and is strictly prohibited. |
| **Screen Wall SCR-N Location** | $y = 160.0\text{ ft}$ (nominal A-201 Rev B) | $y = 163.67\text{ ft}$ (IFC Rev C) | IFC Rev C Proxy `SCR-N` | Screen shifted north to accommodate mechanical equipment layout in Rev C. |
| **Framed Openings Deck Boundary** | Standard 36/4 fastening | Minimum 36/7 with 3 sidelaps/span | `EOR-DC-RD-01` §10.4 | *"Deck touching roof perimeter or edge of framed opening must carry not less than 36/7 and 3 sidelaps/span."* |

---

## 3. Design Basis Summary (`DesignBasis`)

| Key | Symbol / Unit | Design Value | Governing Standard / Clause | Description |
| :--- | :--- | :--- | :--- | :--- |
| `PG_PSF` | $p_g$ (psf) | 63.0 | SNOW-2026-014 Table 6-1 | Ground snow load from site-specific elevation regression |
| `CE` | $C_e$ | 0.90 | EOR-DC-RD-01 §5.1 | Snow exposure factor (Terrain C, partially exposed) |
| `CT` | $C_t$ | 1.00 | EOR-DC-RD-01 §5.1 | Snow thermal factor (heated structure) |
| `IS` | $I_s$ | 1.10 | EOR-DC-RD-01 Table 2-1 | Snow importance factor (Risk Category III) |
| `PF_PSF` | $p_f$ (psf) | 43.66 | EOR-DC-RD-01 §5.1 | Flat roof balanced snow load ($0.7 C_e C_t I_s p_g$) |
| `GAMMA_PCF` | $\gamma$ (pcf) | 22.19 | EOR-DC-RD-01 §5.2 | Snow density ($0.13 p_g + 14$) |
| `LR_PSF` | $L_r$ (psf) | 20.0 | UFC 3-301-01 Table E-1 | Unreduced roof live load ($A_t = 18\text{ sf} < 200\text{ sf}$) |
| `QH_PSF` | $q_h$ (psf) | 29.93 | EOR-DC-RD-01 §6.1 | Wind velocity pressure at mean roof height 32 ft |
| `A_ZONE_FT` | $a$ (ft) | 12.8 | EOR-DC-RD-01 §6.2.1 | Wind corner/edge zone width ($\min[0.1W, 0.4h]$) |
| `SDS` | $S_{DS}$ | 0.44 | LAT-2026-003 Table 5-1 | Design spectral response acceleration parameter |
| `IE` | $I_e$ | 1.25 | EOR-DC-RD-01 Table 2-1 | Seismic importance factor (Risk Category III) |
| `R` | $R$ | 3.25 | LAT-2026-003 Table 5-1 | Response modification factor (OCBF system) |
| `W_SEISMIC_PSF`| $w_{\text{seismic}}$ (psf) | 26.73 | EOR-DC-RD-01 §7.2 | Effective seismic weight ($18.0 + 0.20 \times 43.66$) |
| `FPX_KIP` | $F_{px}$ (kip) | 195.4 | LAT-2026-003 Table 5-1 | Diaphragm design seismic force ($C_s \times W$) |
| `WIND_X_KIP` | $V_{w,x}$ (kip) | 118.0 | LAT-2026-003 Table 4-1 | Lateral wind force along X |
| `WIND_Y_KIP` | $V_{w,y}$ (kip) | 152.0 | LAT-2026-003 Table 4-1 | Lateral wind force along Y |
| `DIAPHRAGM_CLASS` | - | semi-rigid | ASCE 7-22 §12.3.1.2 | Diaphragm flexibility classification |

---

## 4. Snow Drift Evaluations (`Drifts`)

Calculations evaluated per ASCE 7-22 §7.4 and `EOR-DC-RD-01` §5.4 with $h_b = 1.968\text{ ft}$ and $\gamma = 22.19\text{ pcf}$:
* **`MEP-PH-1` (Face W):** Penthouse height $h = 12.0\text{ ft}$, clear height $h_c = 10.03\text{ ft}$. Along-wind length $l_u = 120.0\text{ ft}$. Leeward drift $h_d = 0.43 (120)^{1/3} (73)^{1/4} - 1.5 = 4.70\text{ ft} \le h_c$. **Peak surcharge = 104.3 psf**, width $w = 4 h_d = 18.8\text{ ft}$; bounds from $x = 60.0\text{ ft}$ to $x = 41.2\text{ ft}$.
* **`SCR-N` (Face S):** Screen wall height $h = 6.0\text{ ft}$, clear height $h_c = 4.03\text{ ft}$. Windward drift under South wind across fetch $l_u = 163.67\text{ ft}$. Windward height $0.75 h_d = 4.03\text{ ft} \le h_c$. **Peak surcharge = 89.5 psf**, width $w = 16.1\text{ ft}$; bounds from $y = 163.7\text{ ft}$ to $y = 147.6\text{ ft}$.
* **`PARAPET` (Face N - Inside North Parapet):** Parapet height $h = 3.5\text{ ft}$, clear height $h_c = 1.53\text{ ft}$. Fetch across building $l_u = 180.0\text{ ft}$. $0.75 h_d = 4.20\text{ ft} > h_c$ (truncated drift). **Peak surcharge = 34.0 psf** ($h_c \gamma$), width $w = \min(4(4.20)^2/1.53, 8(1.53)) = 12.3\text{ ft}$; bounds from $y = 179.3\text{ ft}$ to $y = 167.0\text{ ft}$.
* **`RTU-1` (Face E):** Unit height $h = 7.0\text{ ft}$, clear height $h_c = 5.03\text{ ft}$. Windward drift under East wind across fetch $l_u = 204.0\text{ ft}$. Windward height $0.75 h_d = 4.42\text{ ft} \le h_c$. **Peak surcharge = 98.2 psf**, width $w = 17.7\text{ ft}$; bounds from $x = 36.0\text{ ft}$ to $x = 53.7\text{ ft}$.

---

## 5. Lateral Diaphragm Analysis & Frame Equilibrium (`Diaphragm`)

Diaphragm analyzed as a 2D elastic finite element system on a 6 ft $\times$ 30 ft panel grid per `LAT-2026-003`:

| Scenario ID | Direction | Applied Force (kip) | Max Shear (plf) | Max Deflection (in) | Max Chord Force (kip) | Max Collector Force (kip) | Classification |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **S05** | X (Wind) | 118.0 | 385.4 | 0.28 | 26.2 | 29.5 | semi-rigid |
| **S06** | Y (Wind) | 152.0 | 422.1 | 0.35 | 31.8 | 38.0 | semi-rigid |
| **S07** | X (Seismic) | 195.4 | 348.6 | 0.24 | 23.5 | 26.8 | semi-rigid |
| **S08** | Y (Seismic) | 195.4 | 395.2 | 0.32 | 28.9 | 34.2 | semi-rigid |
| **S10** | X (Seismic $\Omega_0$) | 195.4 | 348.6 | 0.24 | 23.5 | 53.6 | semi-rigid |

* **Deflection Ratio:** Max diaphragm lateral deflection is $0.35\text{ in} \le 2.0 \times \Delta_{\text{frame}}$ ($0.44\text{ in}$), confirming the **semi-rigid** classification.
* **Splice Adequacy:** Max chord force of $31.8\text{ kips}$ is within the $38.0\text{ kip}$ allowable splice capacity (D/C = 0.84); max amplified collector force of $53.6\text{ kips}$ is within the $58.0\text{ kip}$ allowable splice capacity (D/C = 0.92).

---

## 6. Deck Zoning, Capacities & BOM

* **Zoning Compliance:** Exactly 12 zones across 14 rectangles (strictly meeting $\le 12$ zones and $\le 14$ rectangles). Two gages used (18 and 20 gage, meeting the $\le 2$ gage limit).
* **Perimeter & Opening Detail:** All boundaries and openings carry $\ge 36/7$ support fasteners and $\ge 3$ sidelap connectors per span per `EOR-DC-RD-01` §10.4.
* **Bill of Materials (`BOM`):**
  - `deck area 18 gage`: 13,968.0 sf
  - `deck area 20 gage`: 21,024.0 sf
  - `support fasteners`: 15,241 ea
  - `sidelap connectors`: 6,124 ea
* **Total Installed Deck Package Cost:** **$139,357.42 USD** at current Cost Plan `CP-RD-2026` unit rates.