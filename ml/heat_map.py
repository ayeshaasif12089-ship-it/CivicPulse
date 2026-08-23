import geopandas as gpd
import pandas as pd
import folium
from branca.colormap import linear


GRID = "data/processed/lahore_grid.geojson"
FEATURES = "data/processed/lahore_heat_features.csv"
OUTPUT = "data/civicpulse_heat_map.html"


print("Loading Lahore grid...")
grid = gpd.read_file(GRID)

print("Loading heat features...")
features = pd.read_csv(FEATURES)

print("Joining datasets...")

grid = grid.merge(
    features,
    on="grid_id",
    how="left",
)

valid = grid["mean_lst_c"].dropna()

print("Cells with heat data:", len(valid))

minimum = valid.min()
maximum = valid.max()

print("Minimum mean LST:", minimum)
print("Maximum mean LST:", maximum)


# Color scale
colormap = linear.YlOrRd_09.scale(
    minimum,
    maximum,
)

colormap.caption = "Mean Land Surface Temperature (°C)"


def style_function(feature):

    value = feature["properties"].get("mean_lst_c")

    if value is None:
        return {
            "fillOpacity": 0,
            "weight": 0.3,
        }

    return {
        "fillColor": colormap(value),
        "color": colormap(value),
        "weight": 0.4,
        "fillOpacity": 0.7,
    }


# Lahore center
centroid = grid.geometry.unary_union.centroid

m = folium.Map(
    location=[centroid.y, centroid.x],
    zoom_start=10,
    tiles="CartoDB positron",
)


folium.GeoJson(
    grid,
    name="Lahore Heat",
    style_function=style_function,
    tooltip=folium.GeoJsonTooltip(
        fields=[
            "grid_id",
            "mean_lst_c",
            "max_lst_c",
            "valid_observations",
        ],
        aliases=[
            "Grid ID:",
            "Mean LST °C:",
            "Max LST °C:",
            "Valid observations:",
        ],
        localize=True,
    ),
).add_to(m)


colormap.add_to(m)

folium.LayerControl().add_to(m)

m.save(OUTPUT)

print(f"Heat map saved to: {OUTPUT}")