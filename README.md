# Antigravity PLE Engine (`v2.0.0-champion`)

Open-source zero-trust physical-engineering agent harness for **Google Cloud AI Research — Physical-Engineering's Last Exam (PLE)**.

Licensed under the **Apache License 2.0**.

---

## Architectural Highlights

`antigravity-ple-engine` pairs `google-cloud/gemini-3.8-flash` (configurable via `submission.yaml`) with deterministic pure-Python engineering solvers, 3D spatial routing, blind corpus-direct verification, and atomic deliverable rollback inside Stage 2 offline sandboxes (`debian:bookworm`, 2 vCPU, 4 GB RAM, `egress: none`, 6-hour wall-clock limit):

1. **Container Toolkit Provisioner & Pre-Flight Corpus/Rule Scanner (`serve.py`):**
   - Automatically provisions `/tmp/agy_ple/engineering_kernel.py` and `/tmp/agy_ple/spatial_ifc_engine.py` into the isolated task container without polluting `/app`.
   - Scans PDFs, OpenXML workbooks (`workbook.xml.rels`-aware), DOCX specs, DXF drawings, and IFC4 models page-by-page under strict memory bounds to build `/tmp/agy_ple/CORPUS_INDEX.json` and `/tmp/agy_ple/CANDIDATE_RULES.json` before the first LLM turn.
2. **Multi-Discipline Deterministic Engineering Kernel (`engineering_kernel.py` v3.0):**
   - Pure-Python (`math` stdlib, zero external runtime bloat) solvers covering 14+ disciplines and Stage 2 domains:
     - **Structural & Constructability:** ACI 318-19 (two-way punching with $\lambda_s$ size effect, flexure, Chapter 17 concrete anchor breakout), AISC 360-16 / 341-16 (LTB, Table J3.2 bolts, coped-beam block shear $U_{bs}=0.5/1.0$, fillet welds, prying action + combined tension-shear Eq. J3-3a, SMF Strong-Column/Weak-Beam $1.1 R_y F_y Z$), ASCE 7-16 ($F_{px}$ diaphragm bounds, $\Omega_0$ collectors, additive-only rigid diaphragm torsion, SDI roof deck wind uplift LRFD vs ASD), crane rigging sling tension.
     - **Electrical MV/LV:** Neher-McGrath underground duct-bank ampacity with Kennelly image mutual heating, IEEE 1185 cable pulling tension & sidewall bearing pressure (SWBP), NEC 125% continuous + $75^\circ\text{C}$ terminal cap + 3%/5% combined voltage drop + NEC 110.26 working/dedicated space + SCCR, IEEE 1584 arc flash, IEEE 80 ground grid touch/step voltage, IEEE 485 UPS sizing.
     - **Geotechnical, Civil & Water:** Driven/drilled pile $\alpha/\beta$ capacity & Converse-Labarre group efficiency, retaining wall overturning/sliding & middle-third kern ($e \le B/6$), primary + Mesri secondary consolidation ($C_\alpha$), undrained vs drained bearing capacity, emergency spillway weir & freeboard, EPA wastewater & AASHTO highway geometry.
     - **Mechanical, Fire, Cleanroom & Healthcare:** Data-center PCW flushing velocity tiers & turbulent Reynolds verification, NIST Handbook 135 25-year cooling-tower LCCA with exact dissolved-solids blowdown ($B = \frac{E}{\text{CoC}-1} - D$) and VFD affinity laws, ASHRAE psychrometrics, pump $\text{NPSH}_a$, hydronic valve authority $N$, ASME B31.3 thermal expansion loops, NFPA 13 remote area + hose stream vs hydrant curve, ISO 14644 / ASHRAE 170 orifice room pressurization cascades, IBC school egress.
   - **`OptimizationGuardband` (`Sizing` vs `Verification` Separation):** Applies domain $\epsilon$-margins when sizing catalog components for $O'$ cost/weight optimization while enforcing exact unbuffered code limits ($\epsilon = 0$) when auditing existing designs.
3. **Implicit Sparse 3D Hanan-Grid MEP Router & IFC4 Validator (`spatial_ifc_engine.py` v2.0):**
   - Exact $0.000\text{ mm}$ terminal port coordinate injection, Minkowski obstacle + insulation + clearance inflation, rotated Oriented Bounding Box (OBB) Liang-Barsky clipping for skewed `-offset` grids, equipment port-collar breakout, same-net Steiner T-branching, gravity pipe slope checking, and pure-Python STEP/IFC4 spatial hierarchy + GUID + reference auditing.
4. **Blind Corpus-Direct EOR Verifier & 5-Tier Hierarchy of Authority (`serve.py`):**
   - Eliminates confirmation bias by withholding the Planner's plan from the Verifier; enforces statutory code > signed EOR Addendum/RFI > IFC specs/drawings > submittals > unofficial emails.
5. **Cache-Preserving Context Checkpoints & Persistent `PROJECT_STATE.json` (`serve.py`):**
   - Batch checkpoint compaction preserves immutable prompt prefixes across 10–15 consecutive turns for high prompt-cache hit rates while re-anchoring `/tmp/agy_ple/PROJECT_STATE.json` provenance across 6-hour runs.
6. **Atomic Deliverable Snapshots, Dual `<f>`/`<v>` Excel Audit & Cancel-Safe Sync (`serve.py`):**
   - Snapshots deliverables under `/tmp/agy_ple/snapshots/best/` (capped within 150 MB `/tmp` quota) and automatically rolls back if a late fix round degrades or corrupts outputs; inspects OpenXML formulas `<f>` + cached values `<v>`, flags CSI Division 26 unresolved `[Option A] [Option B]` brackets, and exits instantaneously on evaluator `cancel`.

---

## Repository Layout

| File | Purpose |
|---|---|
| `submission.yaml` | PLE model specification (`google-cloud/gemini-3.8-flash`), `uv` install & `serve.py` command |
| `serve.py` | Pre-flight scanner, Planner -> Worker -> Blind Verifier loop, MCP client tools & snapshot rollback |
| `taskbridge.py` | WebSocket evaluation protocol server, container `Session`, `Relay`, and `MCPClient` |
| `engineering_kernel.py` | Pure-Python multi-discipline engineering solvers, `OptimizationGuardband` & `ZeroTrustVerificationKernel` |
| `spatial_ifc_engine.py` | 3D Hanan-Grid A* MEP router, Rotated OBB clash/clearance engine & `IFC4PureValidator` |
| `requirements.txt` | Pinned `openai` and `websockets` runtime dependencies |
| `test_super_kernel.py` | Core 23-test baseline engineering regression suite |
| `test_v2_champion.py` | Comprehensive v2.0 unit & integration suite (solvers, 3D MEP routing, IFC4, Blind Verifier & rollback) |
| `artifacts/` | Recorded dev-set evaluation deliverables and `manifest.json` |

---

## Local Verification & Reproduction

Run the complete unit and integration test suite (zero external services or API keys required):

```bash
python -m unittest discover -s . -p "test_*.py" -v
```

Validate with the official PLE competition kit:

```bash
uv run python -m kit check /path/to/antigravity-ple-engine
uv run python -m kit artifacts /path/to/antigravity-ple-engine
```
