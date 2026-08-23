import pandas as pd

INPUT = "data/processed/civicpulse_features.csv"

print("Loading CivicPulse dataset...")

df = pd.read_csv(INPUT)

analysis = df[df["analysis_ready"]].copy()

print("Analysis-ready cells:", len(analysis))

# Correlation
correlation = analysis[
    ["mean_lst_c", "mean_ndvi"]
].corr().iloc[0, 1]

print("\nHeat–vegetation correlation:")
print(f"{correlation:.4f}")

# Split cells into vegetation quartiles
analysis["vegetation_group"] = pd.qcut(
    analysis["mean_ndvi"],
    q=4,
    labels=[
        "Very Low Vegetation",
        "Low Vegetation",
        "High Vegetation",
        "Very High Vegetation",
    ],
)

summary = (
    analysis
    .groupby("vegetation_group", observed=True)
    .agg(
        cells=("grid_id", "count"),
        mean_ndvi=("mean_ndvi", "mean"),
        mean_lst_c=("mean_lst_c", "mean"),
        max_lst_c=("max_lst_c", "mean"),
    )
    .reset_index()
)

print("\nHeat by vegetation group:")
print(summary.to_string(index=False))

# Hottest cells
hottest = (
    analysis
    .sort_values("mean_lst_c", ascending=False)
    .head(10)
)

print("\nTop 10 hottest grid cells:")
print(
    hottest[
        [
            "grid_id",
            "mean_lst_c",
            "max_lst_c",
            "mean_ndvi",
        ]
    ].to_string(index=False)
)