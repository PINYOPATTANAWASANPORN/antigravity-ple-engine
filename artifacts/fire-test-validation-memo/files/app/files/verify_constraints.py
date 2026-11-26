import os
from docx import Document

def verify():
    print("=== CFD ME Validation & Constraint Verification ===" )
    memo_path = 'output/CFDME-2025-041_E119_validation_memo.docx'
    assert os.path.exists(memo_path), f"Validation memo not found at {memo_path}"
    
    doc = Document(memo_path)
    text = "".join([p.text for p in doc.paragraphs])
    
    # Check key engineering terms and numbers in text
    assert "118 min" in text, "Missing official D = 118 min"
    assert "131 min" in text, "Missing simulation S = 131 min"
    assert "+13 min" in text, "Missing error E = +13 min"
    assert "129 min" in text, "Missing Bianca's revised figure 129 min"
    assert "163 min" in text, "Missing test average rise 163 min"
    assert "177 min" in text, "Missing simulation average rise 177 min"
    assert "±8.8 min" in text or "8.77 min" in text or "±9 min" in text, "Missing uncertainty u_val"
    assert "Item 6" in text, "Missing peer review checklist item 6 closure"
    assert "Ironwood" in text, "Missing Ironwood certification reference"
    assert "Red Butte" in text, "Missing Red Butte reference"
    
    print(f"Validation memo verified successfully: {memo_path}")
    print("HARD_PASS=True")

if __name__ == '__main__':
    verify()
