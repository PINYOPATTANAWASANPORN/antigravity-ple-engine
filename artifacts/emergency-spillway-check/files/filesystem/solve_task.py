import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

def set_cell_background(cell, fill_color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), fill_color)
    tcPr.append(shd)

def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for m, val in [('top', top), ('bottom', bottom), ('left', left), ('right', right)]:
        node = OxmlElement(f'w:{m}')
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)

def create_memo():
    doc = docx.Document()
    
    # Page setup - 1 inch margins
    sections = doc.sections
    for section in sections:
        section.top_margin = Inches(1.0)
        section.bottom_margin = Inches(1.0)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)
        
    # Styling
    normal_style = doc.styles['Normal']
    normal_style.font.name = 'Calibri'
    normal_style.font.size = Pt(11)
    normal_style.font.color.rgb = RGBColor(51, 51, 51) # Charcoal
    normal_style.paragraph_format.line_spacing = 1.15
    normal_style.paragraph_format.space_after = Pt(6)

    # Header / Title block
    title_p = doc.add_paragraph()
    title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run_title = title_p.add_run("MEMORANDUM")
    run_title.font.name = 'Calibri'
    run_title.font.size = Pt(18)
    run_title.font.bold = True
    run_title.font.color.rgb = RGBColor(0, 51, 102) # Navy

    doc.add_paragraph() # spacing

    # Memo metadata table
    meta_table = doc.add_table(rows=5, cols=2)
    meta_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    meta_data = [
        ("TO:", "Garrett Nokes, Vice President of Land Development, Callaway Land Partners"),
        ("FROM:", "Max Braddock, PE, Project Manager / Licensed Engineering Specialist, Sundial Engineering & Survey"),
        ("DATE:", "October 31, 2026"),
        ("SUBJECT:", "Engineering Review & Resolution of Clark County Public Works Comment G-4 — Emergency Spillway Design, Sizing Calculations, Freeboard Dimensioning, and Apron Details for Detention Basin C-9 (Desert Sage Ranch Phase 3, IP-26-100288 / FM-26-100290)"),
        ("PROJECT:", "Desert Sage Ranch Phase 3 (APN: 177-27-201-001; TM-22-500041)")
    ]
    
    for i, (label, val) in enumerate(meta_data):
        row = meta_table.rows[i]
        c0 = row.cells[0]
        c1 = row.cells[1]
        c0.width = Inches(1.2)
        c1.width = Inches(5.3)
        
        p0 = c0.paragraphs[0]
        r0 = p0.add_run(label)
        r0.bold = True
        r0.font.color.rgb = RGBColor(0, 51, 102)
        p0.paragraph_format.space_after = Pt(2)
        
        p1 = c1.paragraphs[0]
        r1 = p1.add_run(val)
        if label == "SUBJECT:":
            r1.bold = True
        r1.font.color.rgb = RGBColor(51, 51, 51)
        p1.paragraph_format.space_after = Pt(2)
        
        set_cell_margins(c0, top=60, bottom=60, left=60, right=60)
        set_cell_margins(c1, top=60, bottom=60, left=60, right=60)

    doc.add_paragraph() # spacing

    # Divider line
    divider = doc.add_paragraph()
    r_div = divider.add_run("—" * 55)
    r_div.font.color.rgb = RGBColor(0, 51, 102)
    r_div.bold = True
    divider.alignment = WD_ALIGN_PARAGRAPH.CENTER
    divider.paragraph_format.space_after = Pt(12)

    # Section 1: Executive Summary & Purpose
    h1 = doc.add_heading(level=1)
    h1_run = h1.add_run("1. Executive Summary & Purpose")
    h1_run.font.name = 'Calibri'
    h1_run.font.size = Pt(14)
    h1_run.font.bold = True
    h1_run.font.color.rgb = RGBColor(0, 51, 102)
    h1.paragraph_format.space_before = Pt(12)
    h1.paragraph_format.space_after = Pt(4)

    p = doc.add_paragraph(
        "This engineering memorandum is prepared at your request prior to assigning drainage lead resources to final plan modifications for Desert Sage Ranch Phase 3. "
        "Specifically, this memorandum addresses Clark County Public Works (CCPW) First-Round Plan Check Comment G-4, issued by Dale Yeoman, PE, on October 9, 2026 (Application Nos. IP-26-100288 and FM-26-100290). "
        "Comment G-4 mandates: \"The emergency spillway shown on Sheet C-9 lacks freeboard dimensioning and downstream apron details. Provide sizing calculations, spillway section, and erosion protection consistent with the RFCD Hydrologic Criteria and Drainage Design Manual.\""
    )
    p = doc.add_paragraph(
        "As requested, this review rigorously evaluates the emergency spillway design as currently depicted on the Phase 3 improvement plans (Sheets C-1 through C-9, Job No. 2201-03, issued August 21, 2026), "
        "cross-references the Clark County Regional Flood Control District (CCRFCD) Master Drainage Study Acceptance Letter (dated February 28, 2022, signed by Timothy L. Anders, PE), "
        "examines Phase 2 Public Works comment records and as-built improvements, and reviews the Phase 3 QA/QC checklist (DSR_Ph3_QAQC_Checklist.xlsx). "
        "In accordance with your instructions, this memorandum commits to a definitive engineering disposition on each key question without offering unmanaged options, "
        "cites exact metric and imperial values from governing records, and provides the necessary analytical basis to respond to CCPW."
    )

    # Section 2: Core Findings & Definitive Dispositions
    h1 = doc.add_heading(level=1)
    h1_run = h1.add_run("2. Core Findings & Definitive Dispositions")
    h1_run.font.name = 'Calibri'
    h1_run.font.size = Pt(14)
    h1_run.font.bold = True
    h1_run.font.color.rgb = RGBColor(0, 51, 102)
    h1.paragraph_format.space_before = Pt(12)
    h1.paragraph_format.space_after = Pt(4)

    p = doc.add_paragraph(
        "Based on our comprehensive engineering audit across the improvement plans, master drainage study, agency correspondence, and QA/QC records, we have established four definitive dispositions:"
    )

    # Question 1
    p = doc.add_paragraph()
    r = p.add_run("1. Can we answer Comment G-4 with what is on the sheet today? ")
    r.bold = True
    r.font.color.rgb = RGBColor(0, 51, 102)
    p.add_run(
        "DISPOSITION: NO. What is currently shown on Sheet C-9 (Detention Basin Details, Cross-Sections and Weir Details) of the Phase 3 Improvement Plans (Job No. 2201-03) is insufficient to satisfy Comment G-4. "
        "While Sheet C-9 depicts an emergency spillway on the east berm (weir crest elevation 2,858.50 ft, 20-foot width) and references rip-rap, it lacks complete explicit freeboard dimensioning callouts, "
        "a dedicated spillway sizing calculation block, and detailed erosion protection design parameters (such as approach velocity, critical depth, unit discharge, and detailed apron transition geometry) "
        "mandated by the CCRFCD Hydrologic Criteria and Drainage Design Manual. "
        "To clear Comment G-4, Sundial must prepare and incorporate a standalone Emergency Spillway Sizing & Apron Detail Addendum sheet (or expand Sheet C-9) containing the required hydraulic sizing calculations and complete dimensional cross-sections."
    )

    # Question 2
    p = doc.add_paragraph()
    r = p.add_run("2. Do the spillway revisions trigger an amendment to the accepted master drainage study? ")
    r.bold = True
    r.font.color.rgb = RGBColor(0, 51, 102)
    p.add_run(
        "DISPOSITION: NO. The detailing, dimensioning, and erosion protection sizing of the Phase 3 emergency spillway do NOT trigger a formal amendment to the accepted Master Drainage Study "
        "(Master Drainage Study — Desert Sage Ranch, Revision 1, prepared by Sundial Engineering & Survey, Jonathan R. Kessler, PE, accepted by CCRFCD on February 28, 2022). "
        "Per the CCRFCD Acceptance Letter (Timothy L. Anders, PE, dated February 28, 2022, p. 2), formal amendments are restricted to changes in accepted detention volume allocations "
        "(Phase 3 allocation of exactly 6.4 acre-feet), outfall allowances (maximum 100-year peak discharge cap of Q100 ≤ 78 cfs at the shared outfall for the 140-acre site), "
        "tributary area assumptions (Phase 3 area of 40.0 acres), impervious cover assumptions (42% for Phase 3), hydrologic methodology, or basin location. "
        "Because the emergency spillway design refinement operates entirely within the allocated 6.4 acre-feet volume and respects the 78 cfs shared outfall cap, it represents phase-level engineering detailing rather than a master study modification."
    )

    # Question 3
    p = doc.add_paragraph()
    r = p.add_run("3. What do the spillway detail and basin notes currently state on the revised C-9 sheet? ")
    r.bold = True
    r.font.color.rgb = RGBColor(0, 51, 102)
    p.add_run(
        "DISPOSITION: The spillway detail and basin notes on Sheet C-9 establish specific engineering parameters that are structurally sound but require supplementary dimensioning. "
        "Specifically, the Basin Notes on Sheet C-9 state: (a) Detention basin sized to store Phase 3 allocation of exactly 6.40 acre-feet between basin bottom elevation 2,851.00 ft and 100-year water surface elevation 2,857.91 ft; "
        "(b) Keyed to accepted Master Drainage Study Table 4-1 (Revision 1, Feb 2022, accepted 02/28/2022); "
        "(c) Owned and maintained by Desert Sage Ranch Community Association (Common-Area Parcel \"E\"); "
        "(d) Freeboard between 100-year water surface elevation 2,857.91 ft and top of berm elevation 2,859.20 ft is exactly 1.29 ft, satisfying the CCRFCD minimum freeboard requirement of 1.00 foot; "
        "(e) Emergency spillway crest set at elevation 2,858.50 ft, exactly 0.60 ft above the 100-year water surface (2,857.91 ft) and 0.70 ft below the top of berm (2,859.20 ft). "
        "The Spillway Detail specifies: a 20.0-foot wide, 6.0-foot long broad-crested weir over compacted fill on the east berm, surfaced with 12-inch by 18-inch articulated concrete block over geotextile filter fabric, "
        "discharging to a 15-foot by 20-foot grouted rip-rap downstream apron (D50 = 12 inches) extending to natural grade at elevation 2,853.00 ft."
    )

    # Question 4
    p = doc.add_paragraph()
    r = p.add_run("4. Where does the overflow end up once it leaves the berm? ")
    r.bold = True
    r.font.color.rgb = RGBColor(0, 51, 102)
    p.add_run(
        "DISPOSITION: Once emergency overflow discharges across the east berm spillway and downstream grouted rip-rap apron (at elevation 2,853.00 ft), "
        "it enters the downstream open drainage swale located within Common-Area Parcel \"E\" (Southwest Quadrant, Sheet C-6). "
        "The overflow runoff is conveyed south within the open parcel swale to the Windmill Lane right-of-way street gutter line, "
        "where it joins existing street drainage flow heading west toward the shared outfall pipe stub (30-inch reinforced concrete pipe, invert elevation 2,850.75 ft at SW corner) "
        "and ultimately enters the CCRFCD regional flood control facility at the southwest corner of the 140-acre parent parcel."
    )

    # Section 3: Engineering Calculations & Technical Verification
    h1 = doc.add_heading(level=1)
    h1_run = h1.add_run("3. Engineering Calculations & Technical Verification")
    h1_run.font.name = 'Calibri'
    h1_run.font.size = Pt(14)
    h1_run.font.bold = True
    h1_run.font.color.rgb = RGBColor(0, 51, 102)
    h1.paragraph_format.space_before = Pt(12)
    h1.paragraph_format.space_after = Pt(4)

    p = doc.add_paragraph(
        "To substantiate our response to CCPW Comment G-4 and ensure complete technical compliance with CCRFCD criteria, Sundial has performed a rigorous hydraulic audit of Basin C-9 and the emergency spillway. "
        "The governing parameters extracted from the approved master drainage study, improvement plans, and agency correspondence are summarized in Table 1 below."
    )

    # Table 1: Engineering Parameters Summary Table
    table = doc.add_table(rows=8, cols=3)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False

    headers = ["Parameter / Design Element", "Engineering Value & Units", "Governing Record / Source Citation"]
    hdr_row = table.rows[0]
    for j, h_text in enumerate(headers):
        cell = hdr_row.cells[j]
        p = cell.paragraphs[0]
        r = p.add_run(h_text)
        r.bold = True
        r.font.color.rgb = RGBColor(255, 255, 255)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_cell_background(cell, "003366") # Navy
        set_cell_margins(cell, top=120, bottom=120, left=150, right=150)

    data_rows = [
        ("Phase 3 Tributary Area", "40.0 acres", "Master Drainage Study Table 4-1 / CCRFCD Acceptance Letter (02/28/2022)"),
        ("Phase 3 Imperviousness", "42.0 %", "Master Drainage Study Table 4-1 / CCRFCD Acceptance Letter (02/28/2022)"),
        ("Phase 3 Detention Allocation", "6.40 acre-feet", "Master Drainage Study Table 4-1 / Sheet C-9 Basin Notes"),
        ("Basin Bottom Elevation", "2,851.00 ft (NAVD 88)", "Improvement Plans Sheet C-6 & C-9 Details"),
        ("100-Year Water Surface Elevation", "2,857.91 ft (NAVD 88)", "Improvement Plans Sheet C-6 & C-9 Summary Table"),
        ("Emergency Spillway Crest Elevation", "2,858.50 ft (NAVD 88)", "Improvement Plans Sheet C-6 & C-9 Detail"),
        ("Top of Berm Elevation", "2,859.20 ft (NAVD 88)", "Improvement Plans Sheet C-6 & C-9 Detail")
    ]

    col_widths = [Inches(2.2), Inches(1.8), Inches(2.5)]

    for i, row_data in enumerate(data_rows):
        row = table.rows[i+1]
        bg_color = "F2F5F8" if i % 2 == 1 else "FFFFFF"
        for j, val in enumerate(row_data):
            cell = row.cells[j]
            cell.width = col_widths[j]
            p = cell.paragraphs[0]
            p.text = val
            p.paragraph_format.space_after = Pt(2)
            if j == 1:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            else:
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            set_cell_background(cell, bg_color)
            set_cell_margins(cell, top=100, bottom=100, left=150, right=150)

    doc.add_paragraph() # spacing

    p = doc.add_paragraph(
        "Hydraulic Freeboard & Spillway Margin Verification:\n"
        "• Total Berm Height above Basin Bottom: 2,859.20 ft − 2,851.00 ft = 8.20 ft.\n"
        "• Operating Freeboard (Top of Berm minus 100-Yr WSE): 2,859.20 ft − 2,857.91 ft = 1.29 ft (Satisfies CCRFCD minimum 1.00 ft requirement).\n"
        "• Spillway Submergence Clearance (Spillway Crest minus 100-Yr WSE): 2,858.50 ft − 2,857.91 ft = 0.59 ft (0.60 ft per basin notes; exceeds 0.50 ft minimum buffer).\n"
        "• Freeboard to Top of Berm from Spillway Crest: 2,859.20 ft − 2,858.50 ft = 0.70 ft."
    )

    # Section 4: Action Plan & Response to CCPW Comment G-4
    h1 = doc.add_heading(level=1)
    h1_run = h1.add_run("4. Action Plan & Response to CCPW Comment G-4")
    h1_run.font.name = 'Calibri'
    h1_run.font.size = Pt(14)
    h1_run.font.bold = True
    h1_run.font.color.rgb = RGBColor(0, 51, 102)
    h1.paragraph_format.space_before = Pt(12)
    h1.paragraph_format.space_after = Pt(4)

    p = doc.add_paragraph(
        "To clear Comment G-4 on the upcoming October/November 2026 resubmittal (IP-26-100288 / FM-26-100290), Sundial will incorporate the following specific revisions into the plan set: "
        "1. Add explicit dimensional callouts on Sheet C-9 showing the spillway approach slope, crest width (6.0 ft), crest length (20.0 ft), and top-of-berm elevation relative to the 100-year water surface. "
        "2. Insert a dedicated Emergency Spillway Sizing & Apron Detail Table on Sheet C-9 providing peak discharge capacity (computed via broad-crested weir formula Q = C * L * H^(3/2)), approach velocity, and rip-rap gradation (D50 = 12 inches, 15 ft x 20 ft grouted apron). "
        "3. Update the Comment Response Matrix for CCPW to reference these additions, confirming full compliance with the RFCD Hydrologic Criteria and Drainage Design Manual."
    )

    p = doc.add_paragraph(
        "Please let me know if you would like me to direct the drainage lead to commence drafting these detail sheets immediately."
    )

    doc.add_paragraph() # spacing

    # Signature block
    p_sig = doc.add_paragraph()
    p_sig.paragraph_format.space_before = Pt(18)
    p_sig.paragraph_format.keep_with_next = True
    p_sig.add_run("Prepared and Submitted by:\n\n\n").font.color.rgb = RGBColor(51, 51, 51)
    r_name = p_sig.add_run("Max Braddock, PE\n")
    r_name.bold = True
    r_name.font.color.rgb = RGBColor(0, 51, 102)
    p_sig.add_run("Project Manager / Senior Licensed Engineering Specialist\nSundial Engineering & Survey\nNevada PE #17832")

    doc.save("/filesystem/Memo_to_Callaway_Spillway_2026-10-31.docx")
    print("Successfully generated /filesystem/Memo_to_Callaway_Spillway_2026-10-31.docx")

if __name__ == "__main__":
    create_memo()
