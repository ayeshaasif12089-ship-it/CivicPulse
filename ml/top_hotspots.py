import pandas as pd

INPUT = "data/processed/civicpulse_features.csv"
OUTPUT = "data/processed/top_20_hotspots.csv"


print("Loading CivicPulse dataset...")
df = pd.read_csv(INPUT)

df = df[df["analysis_ready"] == True].copy()

print("Analysis-ready cells:", len(df))


# ============================================================
# 1. HEAT PERCENTILE
# ============================================================

df["heat_percentile"] = (
    df["mean_lst_c"].rank(pct=True)
)


# ============================================================
# 2. VEGETATION PERCENTILE
# ============================================================

df["vegetation_percentile"] = (
    df["mean_ndvi"].rank(pct=True)
)


# ============================================================
# 3. CIVICPULSE RISK SCORE
# Higher heat + lower vegetation = higher risk
# ============================================================

df["risk_score"] = (
    df["heat_percentile"]
    + (1 - df["vegetation_percentile"])
) / 2


# ============================================================
# 4. HEAT CATEGORY
# ============================================================

def heat_category(value):
    if value >= 0.75:
        return "Very High Heat"
    elif value >= 0.50:
        return "High Heat"
    elif value >= 0.25:
        return "Moderate Heat"
    else:
        return "Low Heat"


df["heat_category"] = df["heat_percentile"].apply(
    heat_category
)


# ============================================================
# 5. VEGETATION CATEGORY
# ============================================================

def vegetation_category(value):
    if value <= 0.25:
        return "Very Low Vegetation"
    elif value <= 0.50:
        return "Low Vegetation"
    elif value <= 0.75:
        return "High Vegetation"
    else:
        return "Very High Vegetation"


df["vegetation_category"] = df[
    "vegetation_percentile"
].apply(vegetation_category)


# ============================================================
# 6. OVERALL RISK CATEGORY
# ============================================================

def risk_category(value):
    if value >= 0.80:
        return "Very High Risk"
    elif value >= 0.60:
        return "High Risk"
    elif value >= 0.40:
        return "Moderate Risk"
    else:
        return "Lower Risk"


df["risk_category"] = df["risk_score"].apply(
    risk_category
)


# ============================================================
# 7. SELECT TOP 20 HOTSPOTS
# ============================================================

hotspots = (
    df.sort_values(
        "risk_score",
        ascending=False
    )
    .head(20)
    .copy()
)

hotspots.insert(
    0,
    "rank",
    range(1, len(hotspots) + 1)
)


# ============================================================
# 8. PRINT RESULTS
# ============================================================

print("\nTOP 20 CIVICPULSE HOTSPOTS")
print("=" * 100)

print(
    hotspots[
        [
            "rank",
            "grid_id",
            "mean_lst_c",
            "max_lst_c",
            "mean_ndvi",
            "risk_score",
            "heat_category",
            "vegetation_category",
            "risk_category",
        ]
    ].to_string(index=False)
)


# ============================================================
# 9. SAVE
# ============================================================

hotspots.to_csv(
    OUTPUT,
    index=False,
)

print(
    f"\nSaved: {OUTPUT}"
)