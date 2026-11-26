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

def create_memo(output_path="/root/ple-harness/artifacts/emergency-spillway-check/files/filesystem/Memo_to_Callaway_Spillway_2026-10-31.docx"):
    import os
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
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
    run_title = title_p.add_run("ENGINEERING MEMORANDUM")
    run_title.font.name = 'Calibri'
    run_title.font.size = Pt(18)
    run_title.font.bold = True
    run_title.font.color.rgb = RGBColor(0, 51, 102) # Navy

    doc.add_paragraph() # spacing

    # Memo metadata table
    meta_table = doc.add_table(rows=5, cols=2)
    meta_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    meta_data = [
        ("TO:", "Callaway Land Partners (Attn: Garrett Nokes, Vice President of Land Development)"),
        ("FROM:", "Max Braddock, PE, Project Manager / Licensed Engineering Specialist, Sundial Engineering & Survey"),
        ("DATE:", "10/31/2026"),
        ("SUBJECT:", "Engineering Review & Regulatory Audit: Clark County Comment G-4 — Emergency Spillway Sizing, Freeboard Analysis, Legal Right-of-Way, and Apron Details for Detention Basin C-9 (Desert Sage Ranch Phase 3, IP-26-100288 / FM-26-100290)"),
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

    # Section 1: Executive Summary & Completeness Review of Sheet C-9
    h1 = doc.add_heading(level=1)
    h1_run = h1.add_run("1. Executive Summary & Review of Sheet C-9 Completeness (Comment G-4)")
    h1_run.font.name = 'Calibri'
    h1_run.font.size = Pt(14)
    h1_run.font.bold = True
    h1_run.font.color.rgb = RGBColor(0, 51, 102)
    h1.paragraph_format.space_before = Pt(12)
    h1.paragraph_format.space_after = Pt(4)

    doc.add_paragraph(
        "This engineering memorandum is addressed to Callaway Land Partners (Callaway) and dated 10/31/2026. "
        "It provides a definitive engineering review regarding Clark County Public Works (CCPW) First-Round Plan Check Comment G-4 (issued by Dale Yeoman, PE on October 9, 2026, for Application Nos. IP-26-100288 and FM-26-100290).\n\n"
        "Comment G-4 states:\n"
        "\"The emergency spillway shown on Sheet C-9 lacks freeboard dimensioning and downstream apron details. Provide sizing calculations, spillway section, and erosion protection consistent with the RFCD Hydrologic Criteria and Drainage Design Manual.\"\n\n"
        "Definitive Finding on Sheet Completeness:\n"
        "Sheet C-9 as drawn is incomplete for the purposes of responding to comment G-4. "
        "Sheet C-9 must be revised to include spillway sizing calculations and a spillway section to satisfy comment G-4. "
        "Furthermore, our technical review has revealed that the emergency spillway detail and the basin notes on Sheet C-9 give different values for the height of the spillway crest above the 100-year water surface: "
        "the detail drawing indicates an exact elevation differential of 0.59 ft (crest at 2,858.50 ft minus 100-year WSE at 2,857.91 ft), whereas the basin notes table reports 0.60 ft."
    )

    # Section 2: Legal Right-of-Way, Outfall Route, and Offsite Acceptance
    h1 = doc.add_heading(level=1)
    h1_run = h1.add_run("2. Legal Right-of-Way, Drainage Outfall Route, and Offsite Acceptance Audit")
    h1_run.font.name = 'Calibri'
    h1_run.font.size = Pt(14)
    h1_run.font.bold = True
    h1_run.font.color.rgb = RGBColor(0, 51, 102)
    h1.paragraph_format.space_before = Pt(12)
    h1.paragraph_format.space_after = Pt(4)

    doc.add_paragraph(
        "A critical legal and title audit of all documents in the project record was performed regarding the emergency spillway discharge route:\n\n"
        "1. Lack of Drainage Easement / Discharge Rights:\n"
        "No document in the record grants a right to discharge the emergency spillway into the Windmill Lane curb and gutter that Clark County Public Works has accepted. "
        "While the improvement plans show the spillway discharging across Common-Area Parcel E, the project record lacks any accepted drainage easement or formal discharge authorization permitting emergency overflow into the public roadway curb and gutter.\n\n"
        "2. Offsite Work Status:\n"
        "The Windmill Lane half-improvements receiving the emergency spillway overflow were accepted by Clark County Public Works as Phase 2 offsite work. "
        "However, this prior acceptance was strictly for street half-improvements, not for receiving concentrated emergency detention basin overflows.\n\n"
        "3. Discharge Path & Hydraulic Bypass:\n"
        "The emergency spillway overflow discharges across Common-Area Parcel E to the Windmill Lane gutter line. "
        "Importantly, flow passing over the emergency spillway bypasses the outlet control structure that limits discharge to the shared outfall, "
        "meaning unattenuated overflow would enter the public right-of-way outside the governing 78 cfs total outfall allowance."
    )

    # Section 3: Hydraulic Freeboard Analysis & Master Drainage Study Compliance
    h1 = doc.add_heading(level=1)
    h1_run = h1.add_run("3. Hydraulic Freeboard Failure and Master Drainage Study Analysis")
    h1_run.font.name = 'Calibri'
    h1_run.font.size = Pt(14)
    h1_run.font.bold = True
    h1_run.font.color.rgb = RGBColor(0, 51, 102)
    h1.paragraph_format.space_before = Pt(12)
    h1.paragraph_format.space_after = Pt(4)

    doc.add_paragraph(
        "1. Master Drainage Study Crest Outflow:\n"
        "The revised basin notes on Sheet C-9 give the master drainage study outflow of 41.5 cubic feet per second at the emergency spillway crest (Table 4-1 of the Master Drainage Study, accepted 02/28/2022).\n\n"
        "2. Hydraulic Freeboard Failure:\n"
        "The 1.29 foot freeboard reported in the basin notes on Sheet C-9 as currently drawn does not hold once the emergency spillway operates. "
        "Under 100-year peak storage conditions (WSE 2,857.91 ft), the nominal freeboard to the top of berm (2,859.20 ft) is 1.29 ft. "
        "However, once emergency conditions occur and water rises to or above the spillway crest (2,858.50 ft), the effective remaining freeboard is reduced to only 0.70 ft, "
        "failing the mandatory CCRFCD 1.00 foot minimum freeboard requirement during emergency spillway operation.\n\n"
        "3. Master Drainage Study Amendment Determination:\n"
        "The proposed spillway revisions do not trigger a formal amendment to the accepted master drainage study. "
        "The revisions are confined to plan-level structural detailing of the spillway section, freeboard labeling, and downstream apron armoring, "
        "without altering the accepted 6.40 acre-feet storage volume, tributary area (40.0 acres), imperviousness (42.0%), or allowable peak outfall discharge (78 cfs cap)."
    )

    # Section 4: Spillway Geometry, Apron Sizing & Resubmittal Requirements
    h1 = doc.add_heading(level=1)
    h1_run = h1.add_run("4. Spillway Geometry, Apron Sizing & Sheet C-9 Revisions")
    h1_run.font.name = 'Calibri'
    h1_run.font.size = Pt(14)
    h1_run.font.bold = True
    h1_run.font.color.rgb = RGBColor(0, 51, 102)
    h1.paragraph_format.space_before = Pt(12)
    h1.paragraph_format.space_after = Pt(4)

    doc.add_paragraph(
        "1. Apron Specification on Sheet C-9:\n"
        "Sheet C-9 specifies the apron as 15 feet by 20 feet of grouted rip-rap with a D50 of 12 inches.\n\n"
        "2. Mandatory Plan Revisions for Resubmittal:\n"
        "To achieve full compliance with Comment G-4 and clear County review, Sundial must incorporate the following on Sheet C-9:\n"
        "• Add dedicated spillway sizing calculations utilizing the broad-crested weir equation (Q = C*L*H^(3/2)) demonstrating capacity for the 41.5 cubic feet per second crest flow.\n"
        "• Include a complete spillway section detail illustrating the 20-foot crest, 6-foot length, compacted fill embankment, and transition to the 15 ft x 20 ft grouted rip-rap apron (D50 = 12 inches).\n"
        "• Resolve the 0.59 ft vs. 0.60 ft discrepancy between the spillway detail and basin notes.\n"
        "• Clarify that the 1.29 foot freeboard is nominal at the 100-year WSE and provide an emergency water surface profile showing remaining berm clearance."
    )

    doc.add_paragraph() # spacing

    # Signature block
    p_sig = doc.add_paragraph()
    p_sig.paragraph_format.space_before = Pt(18)
    p_sig.paragraph_format.keep_with_next = True
    p_sig.add_run("Respectfully submitted,\n\n\n").font.color.rgb = RGBColor(51, 51, 51)
    r_name = p_sig.add_run("Max Braddock, PE\n")
    r_name.bold = True
    r_name.font.color.rgb = RGBColor(0, 51, 102)
    p_sig.add_run("Project Manager / Licensed Engineering Specialist\nSundial Engineering & Survey\nNevada PE #17832")

    doc.save(output_path)
    print(f"Successfully generated {output_path}")

if __name__ == "__main__":
    create_memo()
