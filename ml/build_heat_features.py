import pandas as pd

INPUT = "data/processed/lahore_lst.csv"
OUTPUT = "data/processed/lahore_heat_features.csv"

print("Loading LST observations...")

df = pd.read_csv(INPUT)

print("Rows:", len(df))
print("Grid cells:", df["grid_id"].nunique())


features = (
    df.groupby("grid_id")["lst_celsius"]
    .agg(
        mean_lst_c=("mean"),
        max_lst_c=("max"),
        min_lst_c=("min"),
        lst_std_c=("std"),
        valid_observations=("count"),
    )
    .reset_index()
)


# A standard deviation of zero is valid only when
# exactly one observation exists.
one_observation = features["valid_observations"] == 1

features.loc[one_observation, "lst_std_c"] = 0.0


# Cells with zero valid observations should remain
# missing rather than being assigned artificial values.
zero_observations = features["valid_observations"] == 0

features.loc[
    zero_observations,
    ["mean_lst_c", "max_lst_c", "min_lst_c", "lst_std_c"],
] = pd.NA


print("\nCoverage:")
print(
    "Cells with valid LST:",
    (features["valid_observations"] > 0).sum(),
)

print(
    "Cells with no LST:",
    zero_observations.sum(),
)


print("\nHeat feature statistics:")

print(
    features[
        features["valid_observations"] > 0
    ].describe()
)


features.to_csv(
    OUTPUT,
    index=False,
)

print(f"\nSaved: {OUTPUT}")