import geopandas as gpd
import folium

BOUNDARY = "data/raw/heat/lahore_boundary.geojson"
GRID = "data/processed/lahore_grid.geojson"
OUTPUT = "data/lahore_grid_map.html"

print("Loading Lahore boundary and grid...")

lahore = gpd.read_file(BOUNDARY)
grid = gpd.read_file(GRID)

# Center the map on Lahore
centroid = lahore.geometry.iloc[0].centroid

m = folium.Map(
    location=[centroid.y, centroid.x],
    zoom_start=10,
    tiles="CartoDB positron",
)

# Lahore boundary
folium.GeoJson(
    lahore,
    name="Lahore Boundary",
    style_function=lambda feature: {
        "fillOpacity": 0,
        "weight": 3,
    },
).add_to(m)

# 1 km grid
folium.GeoJson(
    grid,
    name="1 km Urban Grid",
    style_function=lambda feature: {
        "fillOpacity": 0,
        "weight": 0.5,
    },
    tooltip=folium.GeoJsonTooltip(
        fields=["grid_id"],
        aliases=["Grid ID:"],
    ),
).add_to(m)

folium.LayerControl().add_to(m)

m.save(OUTPUT)

print(f"Grid cells displayed: {len(grid)}")
print(f"Map saved to: {OUTPUT}")