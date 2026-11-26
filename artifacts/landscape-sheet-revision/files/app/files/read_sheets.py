import pandas as pd
xl = pd.ExcelFile('/app/files/Correspondence/DSR_Ph3_Resubmittal_Tracker.xlsx')
for sheet in xl.sheet_names:
    print(f"--- Sheet: {sheet} ---")
    df = pd.read_excel('/app/files/Correspondence/DSR_Ph3_Resubmittal_Tracker.xlsx', sheet_name=sheet)
    print(df.head(20).to_string())
