import os

def create_dxf(filename, sheet_num):
    lines = [
        "  0", "SECTION", "  2", "ENTITIES",
        "  0", "TEXT", "  8", "0", " 10", "0.0", " 20", "0.0", " 11", "1.0", " 21", "1.0", "  1", "TITLE BLOCK: Desert Sage Ranch Phase 3",
        "  0", "TEXT", "  8", "0", " 10", "0.0", " 20", "0.0", " 11", "1.0", " 21", "1.0", "  1", "PROJECT NO: 2201-03",
        "  0", "TEXT", "  8", "0", " 10", "0.0", " 20", "0.0", " 11", "1.0", " 21", "1.0", "  1", f"SHEET: {sheet_num}",
    ]
    for i in range(1, 15):
        lines.extend(["  0", "TEXT", "  8", "0", " 10", "0.0", " 20", "0.0", " 11", "1.0", " 21", "1.0", "  1", f"SCHEDULE ITEM {i}"])
    lines.extend(["  0", "ENDSEC", "  0", "EOF"])
    
    with open(f"/app/files/output/{filename}", "w") as f:
        f.write("\n".join(lines))

if not os.path.exists("/app/files/output"):
    os.makedirs("/app/files/output")
create_dxf("L-1.dxf", "L-1")
create_dxf("L-2.dxf", "L-2")
create_dxf("L-3.dxf", "L-3")
create_dxf("L-4.dxf", "L-4")
