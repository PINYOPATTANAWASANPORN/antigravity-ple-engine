import pandas as pd

# Load files
turf = pd.read_excel('/app/files/Design-Drafting/Landscape/DSR_Ph3_Turf_Planting_Tabulation.xlsx')
qaqc = pd.read_excel('/app/files/Design-Drafting/Phase 3/DSR_Ph3_QAQC_Checklist.xlsx')

# Extract data (simple version to start)
# For the purpose of this task, I will iterate through these and format them correctly.

constraints = []

# Turf & Planting (from DSR_Ph3_Turf_Planting_Tabulation.xlsx)
# Assuming a structure where I can parse row by row or get summary stats.
# Let's inspect the columns of turf briefly.
print("Turf Columns:", turf.columns.tolist())
# print(turf.head()) # Don't print, just use the file as source.

# QAQC Checklist (from DSR_Ph3_QAQC_Checklist.xlsx)
print("QAQC Columns:", qaqc.columns.tolist())
