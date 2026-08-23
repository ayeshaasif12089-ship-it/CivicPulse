import pandas as pd

INPUT = "data/processed/civicpulse_features.csv"

df = pd.read_csv(INPUT)

df = df[df["analysis_ready"] == True].copy()

# Heat percentile
df["heat_percentile"] = (
    df["mean_lst_c"].rank(pct=True)
)

# Vegetation percentile
df["vegetation_percentile"] = (
    df["mean_ndvi"].rank(pct=True)
)

# Combined screening score
df["risk_score"] = (
    df["heat_percentile"]
    + (1 - df["vegetation_percentile"])
) / 2

hotspots = (
    df.sort_values(
        "risk_score",
        ascending=False
    )
    .head(20)
)

print("\nTOP 20 CIVICPULSE HOTSPOTS")
print("=" * 70)

print(
    hotspots[
        [
            "grid_id",
            "mean_lst_c",
            "max_lst_c",
            "mean_ndvi",
            "risk_score",
        ]
    ].to_string(index=False)
)

hotspots.to_csv(
    "data/processed/top_20_hotspots.csv",
    index=False,
)

print(
    "\nSaved: data/processed/top_20_hotspots.csv"
)