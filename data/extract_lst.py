import glob
import os

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.mask import mask


GRID = "data/processed/lahore_grid.geojson"
LST_FOLDER = "data/raw/heat/lst"
OUTPUT = "data/processed/lahore_lst.csv"

SCALE_FACTOR = 0.02
KELVIN_TO_CELSIUS = 273.15


print("Loading Lahore grid...")

grid = gpd.read_file(GRID)

print("Grid cells:", len(grid))


lst_files = sorted(
    glob.glob(
        os.path.join(
            LST_FOLDER,
            "MOD11A2.061_LST_Day_1km_*.tif",
        )
    )
)

if not lst_files:
    raise RuntimeError("No MODIS LST files found.")

print("LST files:", len(lst_files))


records = []


for file in lst_files:

    print("\nProcessing:")
    print(os.path.basename(file))

    with rasterio.open(file) as src:

        # Reproject grid to MODIS CRS
        grid_projected = grid.to_crs(src.crs)

        for _, cell in grid_projected.iterrows():

            try:

                data, _ = mask(
                    src,
                    [cell.geometry],
                    crop=True,
                    filled=False,
                )

                values = data[0].compressed()

                if len(values) == 0:
                    lst_celsius = np.nan

                else:

                    # Convert raw MODIS value → Kelvin
                    temperature_kelvin = (
                        values.astype(float)
                        * SCALE_FACTOR
                    )

                    # Kelvin → Celsius
                    temperature_celsius = (
                        temperature_kelvin
                        - KELVIN_TO_CELSIUS
                    )

                    lst_celsius = float(
                        np.mean(temperature_celsius)
                    )

            except Exception:
                lst_celsius = np.nan

            records.append(
                {
                    "grid_id": cell["grid_id"],
                    "date_file": os.path.basename(file),
                    "lst_celsius": lst_celsius,
                }
            )


result = pd.DataFrame(records)

print("\nTotal observations:", len(result))

print(
    "Valid LST observations:",
    result["lst_celsius"].notna().sum(),
)

result.to_csv(
    OUTPUT,
    index=False,
)

print(f"\nSaved: {OUTPUT}")