import geopandas as gpd
import pandas as pd
import folium
from branca.colormap import linear


GRID = "data/processed/lahore_grid.geojson"
FEATURES = "data/processed/civicpulse_features.csv"
OUTPUT = "data/civicpulse_risk_map.html"


print("Loading grid...")
grid = gpd.read_file(GRID)

print("Loading CivicPulse features...")
df = pd.read_csv(FEATURES)

print("Joining datasets...")

grid = grid.merge(
    df,
    on="grid_id",
    how="left",
)

analysis = grid[
    grid["analysis_ready"] == True
].copy()

print(
    "Analysis-ready cells:",
    len(analysis)
)


# --------------------------------------------------
# Calculate percentile-based heat and vegetation
# --------------------------------------------------

analysis["heat_percentile"] = (
    analysis["mean_lst_c"]
    .rank(pct=True)
)

analysis["vegetation_percentile"] = (
    analysis["mean_ndvi"]
    .rank(pct=True)
)


# Higher heat + lower vegetation = higher risk
analysis["risk_score"] = (
    analysis["heat_percentile"]
    + (
        1
        - analysis["vegetation_percentile"]
    )
) / 2


# --------------------------------------------------
# Add calculated scores back to the grid
# --------------------------------------------------

score_columns = analysis[
    [
        "grid_id",
        "heat_percentile",
        "vegetation_percentile",
        "risk_score",
    ]
]

grid = grid.merge(
    score_columns,
    on="grid_id",
    how="left",
)


print(
    "Risk scores calculated:",
    grid["risk_score"].notna().sum()
)


# --------------------------------------------------
# Color scale
# --------------------------------------------------

colormap = linear.YlOrRd_09.scale(
    0,
    1,
)

colormap.caption = (
    "CivicPulse Heat-Vegetation Risk Score"
)


# --------------------------------------------------
# Map styling
# --------------------------------------------------

def style_function(feature):

    value = feature["properties"].get(
        "risk_score"
    )

    if value is None:

        return {
            "fillOpacity": 0,
            "weight": 0.3,
            "color": "#666666",
        }

    return {
        "fillColor": colormap(value),
        "color": colormap(value),
        "weight": 0.4,
        "fillOpacity": 0.75,
    }


# --------------------------------------------------
# Map
# --------------------------------------------------

centroid = grid.geometry.union_all().centroid


m = folium.Map(
    location=[
        centroid.y,
        centroid.x,
    ],
    zoom_start=10,
    tiles="CartoDB positron",
)


folium.GeoJson(
    grid,
    name="CivicPulse Heat Risk",
    style_function=style_function,
    tooltip=folium.GeoJsonTooltip(
        fields=[
            "grid_id",
            "mean_lst_c",
            "mean_ndvi",
            "risk_score",
        ],
        aliases=[
            "Grid ID:",
            "Mean LST °C:",
            "Mean NDVI:",
            "Risk Score:",
        ],
        localize=True,
        sticky=True,
    ),
).add_to(m)


colormap.add_to(m)

folium.LayerControl().add_to(m)


# --------------------------------------------------
# Save
# --------------------------------------------------

m.save(OUTPUT)

print(
    f"Risk map saved to: {OUTPUT}"
)