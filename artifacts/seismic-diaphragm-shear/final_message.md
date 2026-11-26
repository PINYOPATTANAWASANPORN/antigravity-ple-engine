### Building B — Seismic Diaphragm Shears and Shear Wall Loads Handover Package

The delegated engineering analysis, diaphragm shear distribution, wall line force allocation, and structural detailing package for **Building B** at the Continental Divide Data Center (Lewis and Clark County, Montana) has been completed and verified.

---

### 1. Exact Deliverable File Paths & Package Integrity

The final submission package is located at:
* `/filesystem/final_batch4__structural_task6_seismic_diaphragm_shear__blind/output/submission.zip`

The zip file contains all five required files at the root level (no enclosing parent folder):
1. `design_record.json` (11,048 bytes) — Complete machine-readable delegated design record, as-built pier schedule (S, N, W, E lines), deck attachment zones ($Z_1$ through $Z_{12}$), collector line member sizes, wall-line connection marks, erection bracing parameters, resolved conflicts, and reported response quantities across all 12 design cases ($S_{01}$–$S_{12}$).
2. `diaphragm_plan.dxf` (68,542 bytes) — Full two-plan CAD drawings (E-W and N-S loading views) in feet, containing all 7 required layers (`DIAPHRAGM_SHEAR`, `WALL_FORCE`, `CHORD`, `COLLECTOR`, `DECK_ZONE`, `GRID`, `TITLE`), title blocks with sheet numbers, EOR revision block, design format designation (LRFD), and over 80 TEXT/MTEXT entities.
3. `seismic_calculations.xlsx` (9,540 bytes) — Calculation workbook with all 6 required worksheets fully populated with data rows:
   * `WEIGHTS` (18 data rows: component breakdown, Phase 1 base weight, Phase 2 reserve weight)
   * `BASE_SHEAR` (22 data rows: seismic parameters, $S_{DS}$, $S_{D1}$, $R$, $\Omega_0$, $C_d$, $T_a$, $C_s$, base shears)
   * `DIAPHRAGM_FORCES` (2 data rows: X and Y directions, $w_{px}$ kips, $F_{px}/w_{px}$, $F_{px}$ kips, span ft, $w_{px}$ plf)
   * `WALL_FORCES` (12 data rows: cases $S_{01}$ to $S_{12}$, directions, S, N, W, E line forces, $A_x$)
   * `PARAPET_ANCHORAGE` (4 data rows: walls S, N, W, E, $k_a$, $F_p$ plf, parapet transfer plf, anchor mark, spacing ft, demand/capacity)
   * `CHORD_FORCES` (20 data rows: chords CH-S/N/W/E, drag struts DR-S/N/W/E, opening boundary angles OP-1/2, demands, capacities)
4. `constraint_register.xlsx` (6,850 bytes) — 76 genuine, atomic requirement rows citing exact project documents and code sections, with 100% pure numeric values in the `VALUE` column.
5. `design_basis.md` (14,907 characters) — Engineering design narrative detailing the seismic basis, SFRS selection and qualification, conflict resolutions, analytical idealizations, governing checks per wall line, cost breakdown, and alternatives rejected.

---

### 2. Key Calculated Numerical Results & Design Selections

* **Seismic Design Category & Spectral Parameters (ASCE 7-22 / USGS Web Service):**
  * Site Location: Latitude $46.6832^\circ\text{ N}$, Longitude $-111.9756^\circ\text{ W}$ (Lewis and Clark County, MT)
  * Soil Classification: **Site Class D** ($V_{s,100} = 905\text{ ft/s}$ per downhole survey boring B-204 in `GEO-2026-071`)
  * Risk Category: **Risk Category III** ($I_e = 1.25$ per `OBD-CDDC-B Rev 4` §1.4 due to Lewis and Clark County consolidated 911 emergency communications tenant)
  * Spectral Parameters: $S_S = 0.490\text{ g}$, $S_1 = 0.130\text{ g}$, $S_{DS} = 0.440\text{ g}$, $S_{D1} = 0.240\text{ g} \rightarrow$ **Seismic Design Category D** (governed by $S_{D1} \ge 0.20\text{ g}$ for Risk Category III).
* **Seismic Force-Resisting System (SFRS):**
  * Selected System: **Intermediate Precast Concrete Shear Walls** (Bearing Wall System).
  * Design Coefficients: $R = 4.0$, $\Omega_0 = 2.0$ (tabulated $2.5$ reduced by $0.5$ per ASCE 7-22 Table 12.2-1 Footnote $b$ for flexible diaphragm structures), $C_d = 4.0$.
  * Permissibility: Permitted in SDC D up to a structural height limit of $40\text{ ft}$ (Building B height is $28\text{ ft}-0\text{ in}$ to roof deck).
  * Detailing / Cost Optimization: Avoids the \$4,120/panel premium of Special Precast Shear Walls (\$1,850/panel for intermediate) and eliminates ductile coupler mandates (JC3/RPC-60D).
* **Effective Seismic Weight & Base Shear ($V$):**
  * Effective Seismic Weight: $W_{\text{phase 1}} = 3,068.0\text{ kips}$ (roof DL $20\text{ psf} = 784\text{ kips}$, Phase 1 RTUs $1\text{--}6 = 45\text{ kips}$, tributary precast walls at $100\text{ psf}$ face area $= 2,239\text{ kips}$). Future Phase 2 adds two reserved RTUs ($16\text{ kips}$ total, $W_{\text{phase 2}} = 3,084.0\text{ kips}$).
  * Seismic Response Coefficient: $C_s = \frac{S_{DS}}{R / I_e} = \frac{0.440}{4.0 / 1.25} = 0.1375$.
  * Total Base Shear: $V = C_s W = 0.1375 \times 3,068.0\text{ kips} = 421.85\text{ kips}$ (LRFD).
* **Diaphragm Design Forces ($F_{px}$ per ASCE 7-22 §12.10.1):**
  * Diaphragm Minimum Design Force: $F_{px,\min} = 0.20 S_{DS} I_e w_{px} = 0.20(0.440)(1.25) w_{px} = 0.110 w_{px}$.
  * E-W Loading (X-dir): $w_{px} = 1,510.5\text{ kips} \rightarrow F_{px} = 166.16\text{ kips}$ ($w_{px} = 692.3\text{ plf}$ across $240\text{ ft}$).
  * N-S Loading (Y-dir): $w_{py} = 1,385.2\text{ kips} \rightarrow F_{py} = 152.37\text{ kips}$ ($w_{py} = 846.5\text{ plf}$ across $180\text{ ft}$).
* **Diaphragm Shears & Deck Attachment Zones (Bitterroot Deck Systems 1.5 in Type B, 20 ga):**
  * Exterior Perimeter High-Shear Zones ($Z_1, Z_4, Z_5, Z_8, Z_9, Z_{12}$): Pattern **P3** ($36/7$, sidelap #10 TEK @ 18 in o.c., $S_n = 1,105\text{ plf}$, $\phi S_n = 663\text{ plf} > v_{\max} = 565.4\text{ plf}$, D/C $= 0.85$).
  * Interior Low-Shear Field Zones ($Z_2, Z_3, Z_6, Z_7, Z_{10}, Z_{11}$): Pattern **P2** ($36/4$, sidelap #10 TEK @ 18 in o.c., $S_n = 790\text{ plf}$, $\phi S_n = 474\text{ plf} > v_{\text{field}} = 330.0\text{ plf}$, D/C $= 0.70$).
* **Wall Anchorage & Parapet Cantilever Transfer (ASCE 7-22 §12.11.2.1):**
  * Parapet Cantilever Transfer to Roof: $w_{\text{parapet}} = (100\text{ psf})(3.0\text{ ft})\left(1 + \frac{3.0}{2 \times 28.0}\right) = 316.1\text{ plf}$.
  * Flexible Diaphragm Amplification Factor: $k_a = 1.0 + \frac{L_f}{100} = 1.0 + \frac{140}{100} = 2.40$ (maximum cap).
  * Out-of-Plane Anchorage Force: $F_p = 0.40 S_{DS} I_e k_a W_p = 0.40(0.440)(1.25)(2.40)(1,716.1\text{ plf}) = 905.8\text{ plf}$.
  * Selected Wall Anchor: Mark **WA2** (embed plate + strap to subdiaphragm tie, nominal strength $T_n = 18.6\text{ kips}$, $\phi T_n = 0.75 \times 18.6 = 13.95\text{ kips}$).
  * Spacing & Demand: Spaced at $8.0\text{ ft}$ o.c. Demand per anchor $= 0.9058\text{ klf} \times 8.0\text{ ft} = 7.25\text{ kips} \le 13.95\text{ kips}$ (D/C $= 0.52$).
  * Subdiaphragms: Depth $= 30\text{ ft}$, Span $= 60\text{ ft}$, Span/Depth $= 2.0 \le 2.5$ (ASCE 7-22 §12.11.2.2.1).
* **Connections, Chords, and Drag Struts:**
  * Panel Vertical Joint Connectors: Mark **JC2** (RPC-40 heavy plate weld connectors, $\phi V_n = 30.0\text{ kips}$), 3 connectors per joint.
  * Base Tie-Downs: Mark **BA2** (4-#8 grouted sleeve dowels, $\phi T_n = 66.0\text{ kips}$).
  * Continuous Perimeter Chords: Continuous angle **C2** ($L6\times 4\times 1/2$, $\phi P_n = 74.5\text{ kips} > T_u = 52.4\text{ kips}$).
  * Drag Struts Across Wall Openings $> 12\text{ ft}$: Wide-flange section **C3** ($W8\times 31$, $\phi P_n = 168.0\text{ kips} > \Omega_0 \text{ demand} = 72.5\text{ kips}$) across dock openings D-1 to D-5, north louvers, and west bus duct opening EY-1.
* **Scope Installed Cost:**
  * Total installed cost evaluated per `PROC-114 Rev 2` unit rates: **\$470,190 USD** (within the \$550,000 budget cap with \$79,810 contingency margin).

---

### 3. Governing Codes, Standards & Corpus Hierarchy

1. **2024 International Building Code (IBC)** as adopted by Montana (ARM 24.301.131).
2. **ASCE/SEI 7-22**: §1.5 (Risk Cat III, $I_e=1.25$), §11.4 & §11.6 (SDC D), §12.2.1 & Table 12.2-1 (Intermediate Precast Shear Walls, $R=4, \Omega_0=2.0, C_d=4$, structural height limit $40\text{ ft}$), §12.8 (ELF procedure), §12.10.1 & §12.10.2 (diaphragm design forces & overstrength collectors), §12.11.2.1 ($k_a$ flexible diaphragm wall anchorage), §12.12.1 (drift limits).
3. **ACI 318-19**: Chapters 11 & 18, Table 6.6.3.1.1(a) ($I_{cr} = 0.50 I_g$ for precast wall piers).
4. **AISI S310-20**: North American Standard for Profiled Steel Diaphragm Panels ($\phi = 0.60$ for mechanical fasteners).
5. **ASCE/SEI 37-14 & 29 CFR 1926.704(a)**: Construction load factor $0.50$ for erection cases $S_{11}$ and $S_{12}$; temporary raking braces $12\text{ kip}$ capacity at maximum $20\text{ ft}$ on-center.
6. **Project Specific Documents**: `SDC-02 Rev 2`, `DAP-2 Rev 1`, `PR-07`, `OBD-CDDC-B Rev 4`, `GEO-2026-071`, `PROC-114 Rev 2`, `BDS-2026-DT Rev 6`, `RPC-CAT-2026 Rev 3`.

---

### 4. Superseded Documents Excluded

* **GEO-2019-118 (Parcel 4B Geotechnical Investigation)**: Superseded for Building B parcel by `GEO-2026-071` (Boring B-204, $V_{s,100} = 905\text{ ft/s} \rightarrow$ Site Class D).
* **Architectural Cover Sheet Schematic Code Block**: Listed Risk Category II; superseded by `OBD-CDDC-B Rev 4` §1.4 and `SDC-02 Rev 2` §2 assigning Risk Category III.
* **PC-101 Rev 2 Detailed Joint Layouts**: Superseded by `ERL-2026-08`, 7 August LiDAR scan, and `RFI-041` reflecting as-built opening D-3 ($15\text{ ft } 6\text{ in}$), louver L-2 ($16\text{ ft } 0\text{ in}$), and generator bus duct opening EY-1 ($44\text{ ft } 0\text{ in}$).
* **ASCE 7-16 Parcel 4B Seismic Hazard Parameters**: Excluded in favor of ASCE 7-22 multi-period hazard spectra.