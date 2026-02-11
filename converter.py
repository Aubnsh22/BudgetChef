import pandas as pd


df = pd.read_excel("SeriesReport-20260123091504_8d24a7.xlsx")
df.to_csv("SeriesReport-20260123091504_8d24a7.csv", index=False)

print("done bb")