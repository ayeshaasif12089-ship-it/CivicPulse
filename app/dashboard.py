# app/dashboard.py

from pathlib import Path

import geopandas as gpd
import pandas as pd
import folium
import streamlit as st
import streamlit.components.v1 as components
from branca.colormap import linear


# ============================================================
# CONFIG
# ============================================================

st.set_page_config(
    page_title="CivicPulse — Lahore Urban Heat Intelligence",
    page_icon="🌡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

BASE_DIR = Path(__file__).resolve().parent.parent

GRID_FILE = BASE_DIR / "data" / "processed" / "lahore_grid.geojson"
FEATURES_FILE = BASE_DIR / "data" / "processed" / "civicpulse_features.csv"
HOTSPOTS_FILE = BASE_DIR / "data" / "processed" / "top_20_hotspots.csv"


# ============================================================
# GLOBAL CSS
# ============================================================

st.markdown(
    """
    <style>

    .stApp {
        background: #0b0f16;
        color: #f5f7fb;
    }

    .main .block-container {
        max-width: 1500px;
        padding-top: 2rem;
        padding-bottom: 3rem;
    }

    section[data-testid="stSidebar"] {
        background: #242630;
    }

    section[data-testid="stSidebar"] * {
        color: #f4f5f7;
    }

    div[data-testid="stVerticalBlock"] {
        gap: 0.8rem;
    }

    .kpi-card {
        background: #f8fafc;
        border-radius: 14px;
        padding: 22px 24px;
        min-height: 125px;
        border: 1px solid #e2e8f0;
        box-shadow: 0 5px 18px rgba(0,0,0,0.12);
    }

    .kpi-title {
        color: #64748b;
        font-size: 14px;
        font-weight: 600;
        margin-bottom: 15px;
    }

    .kpi-value {
        color: #111827;
        font-size: 30px;
        font-weight: 750;
        line-height: 1.1;
    }

    .kpi-description {
        color: #64748b;
        font-size: 12px;
        margin-top: 8px;
    }

    .hero {
        background: linear-gradient(
            135deg,
            #172238 0%,
            #111827 100%
        );
        border: 1px solid #26344b;
        border-radius: 18px;
        padding: 30px 34px;
        margin-bottom: 24px;
    }

    .hero h1 {
        color: #ffffff;
        font-size: 38px;
        margin: 0 0 8px 0;
        font-weight: 800;
    }

    .hero-subtitle {
        color: #dbeafe;
        font-size: 17px;
        font-weight: 650;
        margin-bottom: 12px;
    }

    .hero-description {
        color: #cbd5e1;
        font-size: 14px;
        line-height: 1.7;
        max-width: 850px;
    }

    .section-title {
        color: #f8fafc;
        font-size: 24px;
        font-weight: 750;
        margin-top: 25px;
        margin-bottom: 12px;
    }

    .section-description {
        color: #94a3b8;
        font-size: 14px;
        margin-bottom: 16px;
    }

    .info-box {
        background: #111827;
        border: 1px solid #26344b;
        border-radius: 14px;
        padding: 22px 24px;
        color: #cbd5e1;
        line-height: 1.7;
        margin-top: 18px;
    }

    .info-box strong {
        color: #ffffff;
    }

    .risk-card {
        background: #111827;
        border: 1px solid #293449;
        border-radius: 14px;
        padding: 20px;
        margin-bottom: 12px;
    }

    .risk-number {
        font-size: 26px;
        font-weight: 800;
        color: #ef4444;
    }

    .risk-title {
        color: #f8fafc;
        font-weight: 700;
        font-size: 16px;
        margin-top: 4px;
    }

    .risk-detail {
        color: #94a3b8;
        font-size: 13px;
        margin-top: 8px;
        line-height: 1.6;
    }

    .stDataFrame {
        border-radius: 12px;
        overflow: hidden;
    }

    .stButton button {
        border-radius: 8px;
    }

    </style>
    """,
    unsafe_allow_html=True,
)


# ============================================================
# LOAD DATA
# ============================================================

@st.cache_data
def load_features():

    if not FEATURES_FILE.exists():
        st.error(f"Missing file: {FEATURES_FILE}")
        st.stop()

    return pd.read_csv(FEATURES_FILE)


@st.cache_data
def load_hotspots():

    if not HOTSPOTS_FILE.exists():
        return pd.DataFrame()

    return pd.read_csv(HOTSPOTS_FILE)


@st.cache_data
def load_grid():

    if not GRID_FILE.exists():
        st.error(f"Missing file: {GRID_FILE}")
        st.stop()

    return gpd.read_file(GRID_FILE)


df = load_features()
hotspots = load_hotspots()


# ============================================================
# DATA CLEANING
# ============================================================

if "analysis_ready" in df.columns:

    if df["analysis_ready"].dtype != bool:

        df["analysis_ready"] = (
            df["analysis_ready"]
            .astype(str)
            .str.lower()
            .isin(["true", "1", "yes"])
        )

else:

    df["analysis_ready"] = True


# Numeric environmental columns

numeric_columns = [
    "mean_lst_c",
    "max_lst_c",
    "min_lst_c",
    "lst_std_c",
    "mean_ndvi",
    "max_ndvi",
    "min_ndvi",
    "ndvi_std",
]

for column in numeric_columns:

    if column in df.columns:

        df[column] = pd.to_numeric(
            df[column],
            errors="coerce",
        )


# ============================================================
# ANALYSIS-READY DATA
# ============================================================

analysis = df[
    df["analysis_ready"]
].copy()

analysis = analysis.dropna(
    subset=[
        "mean_lst_c",
        "mean_ndvi",
    ]
).copy()


# ============================================================
# CIVICPULSE RISK SCORE
# ============================================================

analysis["heat_percentile"] = (
    analysis["mean_lst_c"]
    .rank(pct=True)
)

analysis["vegetation_percentile"] = (
    analysis["mean_ndvi"]
    .rank(pct=True)
)

analysis["risk_score"] = (
    analysis["heat_percentile"]
    + (1 - analysis["vegetation_percentile"])
) / 2

analysis["risk_score"] = (
    analysis["risk_score"]
    .clip(0, 1)
)


# ============================================================
# RISK CATEGORIES
# ============================================================

def heat_category(value):

    if value >= 38:
        return "Very High Heat"

    if value >= 37:
        return "High Heat"

    if value >= 35:
        return "Moderate Heat"

    return "Lower Heat"


def vegetation_category(value):

    if value < 0.20:
        return "Very Low Vegetation"

    if value < 0.27:
        return "Low Vegetation"

    if value < 0.33:
        return "Moderate Vegetation"

    return "High Vegetation"


def risk_category(value):

    if value >= 0.875:
        return "Very High Risk"

    if value >= 0.75:
        return "High Risk"

    if value >= 0.50:
        return "Moderate Risk"

    return "Lower Risk"


analysis["heat_category"] = (
    analysis["mean_lst_c"]
    .apply(heat_category)
)

analysis["vegetation_category"] = (
    analysis["mean_ndvi"]
    .apply(vegetation_category)
)

analysis["risk_category"] = (
    analysis["risk_score"]
    .apply(risk_category)
)


# ============================================================
# SIDEBAR
# ============================================================

with st.sidebar:

    st.markdown(
        """
        <div style="
            font-size:24px;
            font-weight:800;
            margin-bottom:5px;
        ">
            🌡️ CivicPulse
        </div>

        <div style="
            color:#94a3b8;
            font-size:13px;
            margin-bottom:28px;
        ">
            Lahore Urban Heat Intelligence
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.divider()

    st.markdown("### Filters")

    min_risk = st.slider(
        "Minimum risk score",
        min_value=0.0,
        max_value=1.0,
        value=0.0,
        step=0.05,
    )

    filtered_hotspots = analysis[
        analysis["risk_score"] >= min_risk
    ].copy()

    st.metric(
        "Matching Hotspots",
        len(filtered_hotspots),
    )

    st.divider()

    st.markdown("### Data Sources")

    st.markdown(
        """
        **MODIS Terra**

        • MOD11A2.061 — Land Surface Temperature

        • MOD13Q1.061 — NDVI

        **Period:** June 2025

        **Study Area:** Lahore

        **Spatial analysis:** Grid-cell based
        """
    )

    st.divider()

    st.caption(
        "CivicPulse environmental screening prototype"
    )


# ============================================================
# HERO
# ============================================================

st.html(
    """
    <div class="hero">

        <h1>🌡️ CivicPulse</h1>

        <div class="hero-subtitle">
            Lahore Urban Heat & Vegetation Intelligence
        </div>

        <div class="hero-description">
            Satellite-based screening of heat exposure and
            vegetation conditions across Lahore.
            CivicPulse combines Land Surface Temperature (LST)
            and vegetation (NDVI) indicators to identify
            locations where higher heat coincides with lower
            vegetation coverage.
        </div>

    </div>
    """
)


# ============================================================
# KPI VALUES
# ============================================================

total_cells = len(df)

analysis_cells = len(analysis)

hotspot_count = (
    len(hotspots)
    if not hotspots.empty
    else min(20, len(analysis))
)

mean_lst = analysis["mean_lst_c"].mean()

max_lst = analysis["max_lst_c"].max()

mean_ndvi = analysis["mean_ndvi"].mean()


# ============================================================
# KPI CARDS
# ============================================================

kpi_columns = st.columns(5)

kpi_data = [

    (
        "Grid Cells",
        f"{total_cells:,}",
        "Total Lahore grid cells",
    ),

    (
        "Analysis Ready",
        f"{analysis_cells:,}",
        "Cells with heat + NDVI data",
    ),

    (
        "Top Hotspots",
        f"{hotspot_count:,}",
        "Highest-risk locations",
    ),

    (
        "Average LST",
        f"{mean_lst:.2f} °C",
        "Mean land surface temperature",
    ),

    (
        "Maximum LST",
        f"{max_lst:.2f} °C",
        "Highest observed LST",
    ),
]


for column, (title, value, description) in zip(
    kpi_columns,
    kpi_data,
):

    with column:

        st.html(
            f"""
            <div class="kpi-card">

                <div class="kpi-title">
                    {title}
                </div>

                <div class="kpi-value">
                    {value}
                </div>

                <div class="kpi-description">
                    {description}
                </div>

            </div>
            """
        )


# ============================================================
# HEAT RISK MAP
# ============================================================

st.html(
    """
    <div class="section-title">
        🗺️ CivicPulse Heat Risk Map
    </div>

    <div class="section-description">
        Combined screening score based on higher land surface
        temperature and lower vegetation coverage.
    </div>
    """
)


@st.cache_data
def create_risk_map():

    grid = load_grid().copy()

    # --------------------------------------------------------
    # Prepare map data directly from analysis
    # --------------------------------------------------------

    map_df = analysis[
        [
            "grid_id",
            "mean_lst_c",
            "mean_ndvi",
            "risk_score",
            "heat_category",
            "vegetation_category",
            "risk_category",
        ]
    ].copy()

    map_df["grid_id"] = pd.to_numeric(
        map_df["grid_id"],
        errors="coerce",
    )

    grid["grid_id"] = pd.to_numeric(
        grid["grid_id"],
        errors="coerce",
    )

    # Remove old matching columns if present

    columns_to_drop = [
        "mean_lst_c",
        "mean_ndvi",
        "risk_score",
        "heat_category",
        "vegetation_category",
        "risk_category",
    ]

    existing_to_drop = [
        c for c in columns_to_drop
        if c in grid.columns
    ]

    if existing_to_drop:

        grid = grid.drop(
            columns=existing_to_drop
        )

    # --------------------------------------------------------
    # Merge
    # --------------------------------------------------------

    grid = grid.merge(
        map_df,
        on="grid_id",
        how="left",
    )

    # Ensure numeric risk score

    grid["risk_score"] = pd.to_numeric(
        grid["risk_score"],
        errors="coerce",
    )

    # --------------------------------------------------------
    # Map center
    # --------------------------------------------------------

    projected_geometry = (
        grid.geometry
        .to_crs("EPSG:32643")
    )

    center_geom = (
        projected_geometry
        .union_all()
        .centroid
    )

    center = (
        gpd.GeoSeries(
            [center_geom],
            crs="EPSG:32643",
        )
        .to_crs("EPSG:4326")
        .iloc[0]
    )

    m = folium.Map(
        location=[
            center.y,
            center.x,
        ],
        zoom_start=10,
        tiles="CartoDB positron",
        control_scale=True,
    )

    # --------------------------------------------------------
    # Risk color scale
    # --------------------------------------------------------

    colormap = linear.YlOrRd_09.scale(
        0,
        1,
    )

    colormap.caption = (
        "CivicPulse Heat-Vegetation Risk Score"
    )

    # --------------------------------------------------------
    # Style
    # --------------------------------------------------------

    def style_function(feature):

        value = feature["properties"].get(
            "risk_score"
        )

        try:

            value = float(value)

        except (
            TypeError,
            ValueError,
        ):

            value = None

        if value is None:

            return {
                "fillColor": "#64748b",
                "fillOpacity": 0.03,
                "color": "#64748b",
                "weight": 0.25,
            }

        value = max(
            0,
            min(1, value),
        )

        return {
            "fillColor": colormap(value),
            "fillOpacity": 0.78,
            "color": colormap(value),
            "weight": 0.45,
        }

    # --------------------------------------------------------
    # Tooltip
    # --------------------------------------------------------

    tooltip = folium.GeoJsonTooltip(
        fields=[
            "grid_id",
            "mean_lst_c",
            "mean_ndvi",
            "risk_score",
            "heat_category",
            "vegetation_category",
            "risk_category",
        ],

        aliases=[
            "Grid ID:",
            "Mean LST °C:",
            "Mean NDVI:",
            "Risk Score:",
            "Heat:",
            "Vegetation:",
            "Risk:",
        ],

        localize=True,
        sticky=True,

        style=(
            "background-color:white;"
            "color:black;"
            "font-family:Arial;"
            "font-size:13px;"
            "padding:8px;"
        ),
    )

    # --------------------------------------------------------
    # GeoJSON
    # --------------------------------------------------------

    folium.GeoJson(
        grid,
        name="CivicPulse Risk",
        style_function=style_function,
        tooltip=tooltip,
        smooth_factor=0.5,
    ).add_to(m)

    colormap.add_to(m)

    folium.LayerControl().add_to(m)

    return m.get_root().render()


risk_map_html = create_risk_map()

components.html(
    risk_map_html,
    height=720,
    scrolling=False,
)


# ============================================================
# HOTSPOT MAP
# ============================================================

st.html(
    """
    <div class="section-title">
        🔥 Top CivicPulse Hotspots
    </div>

    <div class="section-description">
        The highest-risk grid cells identified by the
        combined heat and vegetation screening score.
    </div>
    """
)


@st.cache_data
def create_hotspot_map(minimum_risk=0.0):

    grid = load_grid().copy()

    # --------------------------------------------------------
    # Always use freshly calculated analysis data
    # --------------------------------------------------------

    hotspot_data = analysis[
        analysis["risk_score"] >= minimum_risk
    ].copy()

    hotspot_data = (
        hotspot_data
        .sort_values(
            "risk_score",
            ascending=False,
        )
        .head(20)
        .copy()
    )

    if hotspot_data.empty:

        m = folium.Map(
            location=[
                31.5204,
                74.3587,
            ],
            zoom_start=10,
            tiles="CartoDB positron",
        )

        return m.get_root().render()

    # --------------------------------------------------------
    # Join hotspots with grid
    # --------------------------------------------------------

    hotspot_grid = grid.merge(
        hotspot_data[
            [
                "grid_id",
                "mean_lst_c",
                "max_lst_c",
                "mean_ndvi",
                "risk_score",
                "heat_category",
                "vegetation_category",
                "risk_category",
            ]
        ],
        on="grid_id",
        how="inner",
        suffixes=("", "_hotspot"),
    )

    # --------------------------------------------------------
    # Project
    # --------------------------------------------------------

    projected = hotspot_grid.to_crs(
        "EPSG:32643"
    )

    projected["centroid"] = (
        projected.geometry.centroid
    )

    centroids = projected[
        [
            "grid_id",
            "centroid",
        ]
    ].copy()

    centroids = (
        centroids
        .set_geometry(
            "centroid",
            crs="EPSG:32643",
        )
        .to_crs("EPSG:4326")
    )

    # --------------------------------------------------------
    # Map center
    # --------------------------------------------------------

    center_geom = (
        projected
        .geometry
        .union_all()
        .centroid
    )

    center = (
        gpd.GeoSeries(
            [center_geom],
            crs="EPSG:32643",
        )
        .to_crs("EPSG:4326")
        .iloc[0]
    )

    m = folium.Map(
        location=[
            center.y,
            center.x,
        ],
        zoom_start=10,
        tiles="CartoDB positron",
        control_scale=True,
    )

    # --------------------------------------------------------
    # Markers
    # --------------------------------------------------------

    for _, row in centroids.iterrows():

        hotspot_row = hotspot_data[
            hotspot_data["grid_id"]
            == row["grid_id"]
        ]

        if hotspot_row.empty:
            continue

        hotspot = hotspot_row.iloc[0]

        geometry = row["centroid"]

        lat = geometry.y

        lon = geometry.x

        risk = float(
            hotspot["risk_score"]
        )

        mean_lst_value = float(
            hotspot["mean_lst_c"]
        )

        max_lst_value = float(
            hotspot["max_lst_c"]
        )

        ndvi_value = float(
            hotspot["mean_ndvi"]
        )

        rank = (
            hotspot_data
            .sort_values(
                "risk_score",
                ascending=False,
            )
            .reset_index(drop=True)
            .index[
                hotspot_data
                .sort_values(
                    "risk_score",
                    ascending=False,
                )
                .reset_index(drop=True)["grid_id"]
                == hotspot["grid_id"]
            ]
        )

        rank = (
            int(rank[0]) + 1
            if len(rank)
            else ""
        )

        heat_cat = hotspot[
            "heat_category"
        ]

        vegetation_cat = hotspot[
            "vegetation_category"
        ]

        risk_cat = hotspot[
            "risk_category"
        ]

        # Risk-dependent marker color

        if risk >= 0.875:

            marker_color = "#991b1b"

        elif risk >= 0.75:

            marker_color = "#dc2626"

        elif risk >= 0.50:

            marker_color = "#f97316"

        else:

            marker_color = "#facc15"

        popup_html = f"""
        <div style="
            font-size:14px;
            line-height:1.6;
            min-width:270px;
        ">

            <h3 style="
                margin:0 0 8px 0;
                color:{marker_color};
            ">
                🔥 CivicPulse Hotspot #{rank}
            </h3>

            <hr>

            <b>Grid ID:</b>
            {int(hotspot["grid_id"])}

            <br>

            <b>Risk Score:</b>
            {risk:.3f}

            <br>

            <b>Risk Category:</b>
            {risk_cat}

            <hr>

            <b>Mean LST:</b>
            {mean_lst_value:.2f} °C

            <br>

            <b>Maximum LST:</b>
            {max_lst_value:.2f} °C

            <br>

            <b>Mean NDVI:</b>
            {ndvi_value:.3f}

            <hr>

            <b>Heat:</b>
            {heat_cat}

            <br>

            <b>Vegetation:</b>
            {vegetation_cat}

        </div>
        """

        folium.CircleMarker(
            location=[
                lat,
                lon,
            ],

            radius=9,

            color=marker_color,

            fill=True,

            fill_color=marker_color,

            fill_opacity=0.90,

            weight=2,

            tooltip=(
                f"Hotspot #{rank} | "
                f"Risk: {risk:.3f}"
            ),

            popup=folium.Popup(
                popup_html,
                max_width=360,
            ),

        ).add_to(m)

    return m.get_root().render()


hotspot_map_html = create_hotspot_map(
    min_risk
)

components.html(
    hotspot_map_html,
    height=650,
    scrolling=False,
)


# ============================================================
# HOTSPOT TABLE
# ============================================================

st.html(
    """
    <div class="section-title">
        📊 Hotspot Ranking
    </div>

    <div class="section-description">
        Highest-priority grid cells according to the
        CivicPulse screening score.
    </div>
    """
)


display_hotspots = (
    analysis
    .sort_values(
        "risk_score",
        ascending=False,
    )
    .head(20)
    .copy()
)

display_hotspots = display_hotspots[
    display_hotspots["risk_score"]
    >= min_risk
].copy()

display_hotspots.insert(
    0,
    "rank",
    range(
        1,
        len(display_hotspots) + 1,
    ),
)

table = display_hotspots[
    [
        "rank",
        "grid_id",
        "mean_lst_c",
        "max_lst_c",
        "mean_ndvi",
        "risk_score",
        "heat_category",
        "vegetation_category",
        "risk_category",
    ]
].copy()

table = table.rename(
    columns={
        "rank": "Rank",
        "grid_id": "Grid ID",
        "mean_lst_c": "Mean LST °C",
        "max_lst_c": "Maximum LST °C",
        "mean_ndvi": "Mean NDVI",
        "risk_score": "Risk Score",
        "heat_category": "Heat",
        "vegetation_category": "Vegetation",
        "risk_category": "Risk",
    }
)

st.dataframe(
    table,
    width="stretch",
    hide_index=True,
)


# ============================================================
# ANALYSIS SUMMARY
# ============================================================

st.html(
    """
    <div class="section-title">
        📈 Heat–Vegetation Analysis
    </div>

    <div class="section-description">
        Summary of the relationship between land surface
        temperature and vegetation coverage.
    </div>
    """
)


correlation = analysis[
    [
        "mean_lst_c",
        "mean_ndvi",
    ]
].corr().iloc[0, 1]


vegetation_analysis = analysis[
    [
        "mean_ndvi",
        "mean_lst_c",
        "max_lst_c",
    ]
].dropna().copy()


try:

    vegetation_analysis[
        "vegetation_group"
    ] = pd.qcut(
        vegetation_analysis[
            "mean_ndvi"
        ],
        q=4,
        labels=[
            "Very Low Vegetation",
            "Low Vegetation",
            "High Vegetation",
            "Very High Vegetation",
        ],
        duplicates="drop",
    )

    vegetation_summary = (
        vegetation_analysis
        .groupby(
            "vegetation_group",
            observed=True,
        )
        .agg(
            cells=(
                "mean_ndvi",
                "count",
            ),
            mean_ndvi=(
                "mean_ndvi",
                "mean",
            ),
            mean_lst_c=(
                "mean_lst_c",
                "mean",
            ),
            max_lst_c=(
                "max_lst_c",
                "mean",
            ),
        )
        .reset_index()
    )

except Exception:

    vegetation_summary = (
        pd.DataFrame()
    )


col1, col2 = st.columns(2)


with col1:

    correlation_text = (
        "negative"
        if correlation < 0
        else "positive"
    )

    st.html(
        f"""
        <div class="info-box">

            <strong>
                Heat–Vegetation Correlation
            </strong>

            <br><br>

            <span style="
                font-size:32px;
                font-weight:800;
                color:#f87171;
            ">
                {correlation:.4f}
            </span>

            <br><br>

            The relationship is
            <strong>{correlation_text}</strong>.

            A negative value indicates that areas
            with greater vegetation coverage tend
            to be associated with somewhat lower
            land surface temperatures in this
            screening dataset.

        </div>
        """
    )


with col2:

    if not vegetation_summary.empty:

        st.dataframe(
            vegetation_summary,
            width="stretch",
            hide_index=True,
        )

    else:

        st.info(
            "Vegetation group analysis unavailable."
        )


# ============================================================
# TOP PRIORITY AREAS
# ============================================================

st.html(
    """
    <div class="section-title">
        🚨 Priority Areas
    </div>

    <div class="section-description">
        Locations combining relatively high heat exposure
        with relatively low vegetation coverage.
    </div>
    """
)


priority_data = (
    analysis
    .sort_values(
        "risk_score",
        ascending=False,
    )
    .head(5)
)


priority_cols = st.columns(
    min(5, len(priority_data))
)


for column, (_, row) in zip(
    priority_cols,
    priority_data.iterrows(),
):

    grid_id = row["grid_id"]

    risk = row["risk_score"]

    lst = row["mean_lst_c"]

    ndvi = row["mean_ndvi"]

    with column:

        st.html(
            f"""
            <div class="risk-card">

                <div class="risk-number">
                    #{int(grid_id)}
                </div>

                <div class="risk-title">
                    Priority Grid Cell
                </div>

                <div class="risk-detail">

                    Risk Score:
                    <strong>{risk:.3f}</strong>

                    <br>

                    Mean LST:
                    <strong>{lst:.2f} °C</strong>

                    <br>

                    Mean NDVI:
                    <strong>{ndvi:.3f}</strong>

                </div>

            </div>
            """
        )


# ============================================================
# INTERPRETATION
# ============================================================

st.html(
    """
    <div class="info-box">

        <strong>🧭 How to interpret CivicPulse</strong>

        <br><br>

        CivicPulse is an environmental screening prototype.
        The risk score combines two indicators:

        <br><br>

        <strong>1. Heat exposure</strong><br>

        Higher MODIS Land Surface Temperature contributes
        to a higher risk score.

        <br><br>

        <strong>2. Vegetation coverage</strong><br>

        Lower MODIS NDVI contributes to a higher risk score.

        <br><br>

        Therefore, areas with both relatively high LST and
        relatively low NDVI receive the highest screening
        scores.

        <br><br>

        <strong>Important:</strong>

        This is a screening indicator, not a direct measure
        of human health risk. Additional socioeconomic,
        demographic, built-environment and population
        exposure data should be incorporated before using
        the system for operational decision-making.

    </div>
    """
)


# ============================================================
# FOOTER
# ============================================================

st.markdown(
    """
    <br><br>

    <div style="
        text-align:center;
        color:#64748b;
        font-size:12px;
        padding:20px;
        border-top:1px solid #26344b;
    ">

        CivicPulse • Lahore Environmental Intelligence
        Prototype • MODIS Terra • June 2025

    </div>
    """,
    unsafe_allow_html=True,
)