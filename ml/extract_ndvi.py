import glob
import os

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.mask import mask


GRID = "data/processed/lahore_grid.geojson"
NDVI_FOLDER = "data/raw/heat/ndvi"
OUTPUT = "data/processed/lahore_ndvi.csv"

# MODIS NDVI scale factor
SCALE_FACTOR = 0.0001

print("Loading Lahore grid...")

grid = gpd.read_file(GRID)

print("Grid cells:", len(grid))


ndvi_files = sorted(
    glob.glob(
        os.path.join(
            NDVI_FOLDER,
            "MOD13Q1*.tif",
        )
    )
)

if not ndvi_files:
    raise RuntimeError("No NDVI files found.")

print("NDVI files:", len(ndvi_files))


records = []


for file in ndvi_files:

    print("\nProcessing:")
    print(os.path.basename(file))

    with rasterio.open(file) as src:

        # Convert grid to MODIS CRS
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

                    ndvi = np.nan

                else:

                    # Remove invalid MODIS values
                    values = values[
                        values > -3000
                    ]

                    if len(values) == 0:

                        ndvi = np.nan

                    else:

                        ndvi_values = (
                            values.astype(float)
                            * SCALE_FACTOR
                        )

                        # Keep physically meaningful NDVI
                        ndvi_values = ndvi_values[
                            (ndvi_values >= -1)
                            & (ndvi_values <= 1)
                        ]

                        if len(ndvi_values) == 0:
                            ndvi = np.nan
                        else:
                            ndvi = float(
                                np.mean(ndvi_values)
                            )

            except Exception:
                ndvi = np.nan

            records.append(
                {
                    "grid_id": cell["grid_id"],
                    "date_file": os.path.basename(file),
                    "ndvi": ndvi,
                }
            )


result = pd.DataFrame(records)

print("\nTotal observations:", len(result))

print(
    "Valid NDVI observations:",
    result["ndvi"].notna().sum(),
)

print("\nNDVI statistics:")

print(
    result["ndvi"].describe()
)


result.to_csv(
    OUTPUT,
    index=False,
)

print(f"\nSaved: {OUTPUT}")