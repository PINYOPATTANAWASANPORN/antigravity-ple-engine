import pandas as pd
df = pd.read_excel('/app/files/Design-Drafting/Landscape/DSR_Ph3_Turf_Planting_Tabulation.xlsx', sheet_name='Frontage & Trees')
print(df.to_string())
