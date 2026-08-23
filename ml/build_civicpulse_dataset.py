import pandas as pd

LST_FILE = "data/processed/lahore_heat_features.csv"
NDVI_FILE = "data/processed/lahore_ndvi_features.csv"
OUTPUT = "data/processed/civicpulse_features.csv"

print("Loading heat features...")
lst = pd.read_csv(LST_FILE)

print("Loading vegetation features...")
ndvi = pd.read_csv(NDVI_FILE)

print("LST cells:", len(lst))
print("NDVI cells:", len(ndvi))

# Keep one row per spatial grid cell
df = lst.merge(
    ndvi,
    on="grid_id",
    how="left",
    suffixes=("_lst", "_ndvi"),
)

print("\nCombined cells:", len(df))

print("\nMissing values:")
print(df.isna().sum())

# A cell can only be used for the combined heat + vegetation
# analysis when both variables are available.
df["has_heat"] = df["mean_lst_c"].notna()
df["has_ndvi"] = df["mean_ndvi"].notna()

df["analysis_ready"] = (
    df["has_heat"] & df["has_ndvi"]
)

print(
    "\nAnalysis-ready cells:",
    df["analysis_ready"].sum(),
)

print(
    "Cells missing heat:",
    (~df["has_heat"]).sum(),
)

print(
    "Cells missing NDVI:",
    (~df["has_ndvi"]).sum(),
)

df.to_csv(
    OUTPUT,
    index=False,
)

print(f"\nSaved: {OUTPUT}")