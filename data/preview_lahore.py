import geopandas as gpd
import folium

INPUT = "data/raw/heat/lahore_boundary.geojson"
OUTPUT = "data/lahore_boundary_map.html"

print("Loading Lahore boundary...")

lahore = gpd.read_file(INPUT)

print("CRS:", lahore.crs)
print("Geometry:", lahore.geometry.iloc[0].geom_type)

# Calculate map center
centroid = lahore.geometry.iloc[0].centroid

m = folium.Map(
    location=[centroid.y, centroid.x],
    zoom_start=9,
    tiles="CartoDB positron",
)

folium.GeoJson(
    lahore,
    name="Lahore Boundary",
    tooltip="Lahore District Boundary",
).add_to(m)

folium.LayerControl().add_to(m)

m.save(OUTPUT)

print(f"Map saved to: {OUTPUT}")