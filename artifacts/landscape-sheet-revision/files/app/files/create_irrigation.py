import pandas as pd
data = {
    'Item': ['Street Trees', 'Park Trees', 'Entry Trees', 'Turf Area', 'Shrub Area'],
    'Quantity': [208, 10, 6, 5000, 3000],
    'Unit': ['trees', 'trees', 'trees', 'sqft', 'sqft'],
    'Water Factor': [15, 10, 10, 0.8, 0.5],
    'Demand (gpd)': [3120, 100, 60, 4000, 1500]
}
df = pd.DataFrame(data)
df.to_excel('/app/files/output/DSR_Irrigation_Demand_Worksheet.xlsx', index=False)
