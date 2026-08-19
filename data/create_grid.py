import geopandas as gpd
import numpy as np
from shapely.geometry import box

BOUNDARY = "data/raw/heat/lahore_boundary.geojson"
OUTPUT = "data/processed/lahore_grid.geojson"

print("Loading Lahore boundary...")

lahore = gpd.read_file(BOUNDARY)

# Use a projected CRS so grid cells are measured in meters
lahore_projected = lahore.to_crs("EPSG:32643")

minx, miny, maxx, maxy = lahore_projected.total_bounds

# 1 km × 1 km grid
cell_size = 1000

print("Creating 1 km grid...")

x_values = np.arange(minx, maxx, cell_size)
y_values = np.arange(miny, maxy, cell_size)

cells = []

for x in x_values:
    for y in y_values:
        cells.append(
            box(
                x,
                y,
                x + cell_size,
                y + cell_size,
            )
        )

grid = gpd.GeoDataFrame(
    {"grid_id": range(len(cells))},
    geometry=cells,
    crs=lahore_projected.crs,
)

# Keep only cells that intersect Lahore
grid = gpd.overlay(
    grid,
    lahore_projected,
    how="intersection",
)

# Return to latitude/longitude
grid = grid.to_crs("EPSG:4326")

# Keep only the fields we need
grid = grid[["grid_id", "geometry"]]

grid.to_file(
    OUTPUT,
    driver="GeoJSON",
)

print("Grid cells:", len(grid))
print(f"Grid saved to: {OUTPUT}")