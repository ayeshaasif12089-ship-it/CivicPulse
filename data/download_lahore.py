import json
import geopandas as gpd
from shapely.geometry import shape

INPUT = "data/raw/heat/pak_adm3.json"
OUTPUT = "data/raw/heat/lahore_boundary.geojson"

print("Reading Pakistan district boundaries...")

with open(INPUT, "r", encoding="utf-8") as file:
    data = json.load(file)

features = data["features"]

print("Total features:", len(features))

lahore_feature = None

for feature in features:
    properties = feature.get("properties", {})

    if (
        properties.get("NAME_1") == "Punjab"
        and properties.get("NAME_2") == "Lahore"
        and properties.get("NAME_3") == "Lahore"
    ):
        lahore_feature = feature
        break

if lahore_feature is None:
    raise RuntimeError(
        "Correct Lahore district boundary was not found."
    )

properties = lahore_feature["properties"]

print("Found:")
print("Province:", properties["NAME_1"])
print("Division:", properties["NAME_2"])
print("District:", properties["NAME_3"])

geometry = shape(lahore_feature["geometry"])

print("Geometry:", geometry.geom_type)
print("Valid:", geometry.is_valid)

if not geometry.is_valid:
    geometry = geometry.buffer(0)

lahore = gpd.GeoDataFrame(
    [properties],
    geometry=[geometry],
    crs="EPSG:4326",
)

lahore.to_file(
    OUTPUT,
    driver="GeoJSON",
)

print(f"Saved: {OUTPUT}")