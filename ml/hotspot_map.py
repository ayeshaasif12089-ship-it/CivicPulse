import geopandas as gpd
import pandas as pd
import folium


GRID = "data/processed/lahore_grid.geojson"
HOTSPOTS = "data/processed/top_20_hotspots.csv"
OUTPUT = "data/civicpulse_hotspots.html"


print("Loading Lahore grid...")
grid = gpd.read_file(GRID)

print("Loading hotspot data...")
hotspots = pd.read_csv(HOTSPOTS)

# Get centroids for hotspot cells
hotspot_grid = grid.merge(
    hotspots[["grid_id", "risk_score"]],
    on="grid_id",
    how="inner",
)

hotspot_grid["centroid"] = hotspot_grid.geometry.centroid

centroid = grid.geometry.union_all().centroid

m = folium.Map(
    location=[
        centroid.y,
        centroid.x,
    ],
    zoom_start=10,
    tiles="CartoDB positron",
)


# Add hotspot markers
for _, row in hotspot_grid.iterrows():

    point = row["centroid"]

    popup = f"""
    <b>CivicPulse Hotspot</b><br>
    Grid ID: {row['grid_id']}<br>
    Risk Score: {row['risk_score']:.3f}
    """

    folium.CircleMarker(
        location=[
            point.y,
            point.x,
        ],
        radius=8,
        popup=popup,
        tooltip=f"Grid {row['grid_id']}",
        fill=True,
        fill_opacity=0.9,
    ).add_to(m)


m.save(OUTPUT)

print(
    f"Hotspot map saved to: {OUTPUT}"
)