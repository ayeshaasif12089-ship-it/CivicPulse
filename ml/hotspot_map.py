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

print("Joining hotspot data...")

hotspot_grid = grid.merge(
    hotspots,
    on="grid_id",
    how="inner",
)

print("Hotspots found:", len(hotspot_grid))


# ============================================================
# Calculate accurate centroids
# ============================================================

projected = hotspot_grid.to_crs(epsg=3857)

centroid_points = projected.geometry.centroid

# Convert centroid points back to latitude/longitude
centroid_points = gpd.GeoSeries(
    centroid_points,
    crs="EPSG:3857",
).to_crs(epsg=4326)


# Explicit latitude / longitude columns
hotspot_grid["latitude"] = centroid_points.y.values
hotspot_grid["longitude"] = centroid_points.x.values


# ============================================================
# Map center
# ============================================================

center_lat = hotspot_grid["latitude"].mean()
center_lon = hotspot_grid["longitude"].mean()


m = folium.Map(
    location=[
        center_lat,
        center_lon,
    ],
    zoom_start=10,
    tiles="CartoDB positron",
)


# ============================================================
# Add hotspot markers
# ============================================================

for _, row in hotspot_grid.iterrows():

    risk = float(row["risk_score"])

    # Risk marker color
    if risk >= 0.80:
        color = "red"
    elif risk >= 0.60:
        color = "orange"
    else:
        color = "yellow"


    popup_html = f"""
    <div style="
        font-size:14px;
        line-height:1.6;
        min-width:260px;
    ">

        <h4 style="margin-bottom:8px;">
            🔥 CivicPulse Hotspot #{int(row['rank'])}
        </h4>

        <hr>

        <b>Grid ID:</b>
        {int(row['grid_id'])}
        <br>

        <b>Risk Score:</b>
        {risk:.3f}
        <br>

        <b>Risk Category:</b>
        {row['risk_category']}

        <hr>

        <b>Mean LST:</b>
        {float(row['mean_lst_c']):.2f} °C
        <br>

        <b>Maximum LST:</b>
        {float(row['max_lst_c']):.2f} °C
        <br>

        <b>Mean NDVI:</b>
        {float(row['mean_ndvi']):.3f}

        <hr>

        <b>Heat:</b>
        {row['heat_category']}
        <br>

        <b>Vegetation:</b>
        {row['vegetation_category']}

    </div>
    """


    tooltip_text = (
        f"Hotspot #{int(row['rank'])} | "
        f"Risk: {risk:.3f}"
    )


    folium.CircleMarker(
        location=[
            float(row["latitude"]),
            float(row["longitude"]),
        ],
        radius=9,
        color=color,
        fill=True,
        fill_color=color,
        fill_opacity=0.85,
        weight=2,
        popup=folium.Popup(
            popup_html,
            max_width=350,
        ),
        tooltip=tooltip_text,
    ).add_to(m)


# ============================================================
# Title
# ============================================================

title_html = """
<div style="
    position: fixed;
    top: 10px;
    left: 50%;
    transform: translateX(-50%);
    z-index: 9999;
    background: white;
    padding: 10px 18px;
    border-radius: 8px;
    box-shadow: 0 2px 8px rgba(0,0,0,0.25);
    font-size: 20px;
    font-weight: bold;
">
    CivicPulse — Top 20 Heat Hotspots
</div>
"""

m.get_root().html.add_child(
    folium.Element(title_html)
)


# ============================================================
# Save
# ============================================================

m.save(OUTPUT)

print(
    f"Hotspot map saved to: {OUTPUT}"
)