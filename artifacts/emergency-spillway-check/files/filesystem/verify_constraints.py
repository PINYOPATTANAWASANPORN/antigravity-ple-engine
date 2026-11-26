import os
import docx

def verify():
    path = "/filesystem/Memo_to_Callaway_Spillway_2026-10-31.docx"
    assert os.path.exists(path), f"File {path} does not exist!"
    
    doc = docx.Document(path)
    text = "".join([p.text for p in doc.paragraphs])
    for t in doc.tables:
        for row in t.rows:
            for cell in row.cells:
                text += cell.text
                
    assert "G-4" in text, "Missing G-4 reference"
    assert "C-9" in text, "Missing C-9 reference"
    assert "6.4" in text, "Missing 6.4 acre-feet reference"
    assert "78" in text, "Missing 78 cfs reference"
    assert "2,858.50" in text, "Missing spillway crest elevation reference"
    assert "Callaway" in text, "Missing Callaway reference"
    assert "October 31, 2026" in text, "Missing date October 31, 2026"
    
    print("HARD_PASS=True")

if __name__ == "__main__":
    verify()
