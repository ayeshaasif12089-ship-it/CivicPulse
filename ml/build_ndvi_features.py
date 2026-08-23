import pandas as pd

INPUT = "data/processed/lahore_ndvi.csv"
OUTPUT = "data/processed/lahore_ndvi_features.csv"

print("Loading NDVI observations...")

df = pd.read_csv(INPUT)

print("Rows:", len(df))
print("Grid cells:", df["grid_id"].nunique())

features = (
    df.groupby("grid_id")["ndvi"]
    .agg(
        mean_ndvi=("mean"),
        max_ndvi=("max"),
        min_ndvi=("min"),
        ndvi_std=("std"),
        valid_observations=("count"),
    )
    .reset_index()
)

# Only one observation → standard deviation is zero.
one_observation = features["valid_observations"] == 1

features.loc[
    one_observation,
    "ndvi_std"
] = 0.0

# Keep cells with zero observations as missing.
zero_observations = features["valid_observations"] == 0

features.loc[
    zero_observations,
    ["mean_ndvi", "max_ndvi", "min_ndvi", "ndvi_std"]
] = pd.NA

print("\nCoverage:")
print(
    "Cells with valid NDVI:",
    (features["valid_observations"] > 0).sum()
)

print(
    "Cells with no NDVI:",
    zero_observations.sum()
)

print("\nNDVI feature statistics:")
print(
    features[
        features["valid_observations"] > 0
    ].describe()
)

features.to_csv(
    OUTPUT,
    index=False
)

print(f"\nSaved: {OUTPUT}")