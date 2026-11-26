import pandas as pd
xls = pd.ExcelFile('/app/files/Design-Drafting/Phase 3/DSR_Ph3_QAQC_Checklist.xlsx')
print(xls.sheet_names)
df = pd.read_excel('/app/files/Design-Drafting/Phase 3/DSR_Ph3_QAQC_Checklist.xlsx', sheet_name=0)
print(df.to_string())
