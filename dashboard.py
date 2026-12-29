"""Task 10: Neo-Sousse 2030 interactive smart city dashboard.

Usage: uv run streamlit run dashboard.py
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.db import query

st.set_page_config(
    page_title="Neo-Sousse 2030 — Smart City Analytics",
    page_icon=":material/location_city:",
    layout="wide",
)

# ---------------------------------------------------------------------------
# Constants and visual tokens (aligned with .streamlit/config.toml)
# ---------------------------------------------------------------------------

WHO_PM25_LIMIT = 15.0
SLA_AVAILABILITY_PCT = 90.0
TUNIS_TZ = "Africa/Tunis"
ANOMALY_LIMIT = 50
MAP_CENTER = {"lat": 35.845, "lon": 10.615}
MAP_ZOOM = 10.4
MAP_STYLE = "carto-positron"

BRAND_PRIMARY = "#164E63"
SEMANTIC_GREEN = "#166534"
SEMANTIC_AMBER = "#A16207"
SEMANTIC_ORANGE = "#92400E"
SEMANTIC_RED = "#B91C1C"
MUTED_BAR = "#94A3B8"
SLATE_BAR = "#64748B"

# Warm sand -> amber -> brick crimson (matches chartSequentialColors)
SEQUENTIAL_SCALE = [
    "#FBF6EE",
    "#F5E9D3",
    "#EDD4AB",
    "#E4BA7C",
    "#D89A4F",
    "#CA7A32",
    "#BA5B24",
    "#A43F1E",
    "#8B281B",
    "#6F1915",
]

VEHICLE_COLORS = {
    "Shuttle": "#164E63",
    "Sweeper": "#0F766E",
    "Waste truck": "#B45309",
}

SENSOR_TYPE_LABELS = {
    "air_quality": "Air quality",
    "traffic": "Traffic",
    "energy": "Energy",
    "waste": "Waste",
    "lighting": "Lighting",
}
SENSOR_STATUS_LABELS = {
    "active": "Active",
    "maintenance": "Maintenance",
    "out_of_service": "Out of service",
}
NATURE_LABELS = {
    "curative": "Curative",
    "corrective": "Corrective",
    "predictive": "Predictive",
}
VEHICLE_TYPE_LABELS = {
    "shuttle": "Shuttle",
    "sweeper": "Sweeper",
    "waste_truck": "Waste truck",
}
ENERGY_LABELS = {
    "electric": "Electric",
    "hybrid": "Hybrid",
    "hydrogen": "Hydrogen",
}
MOBILITY_LABELS = {
    "car": "Car",
    "public_transport": "Public transport",
    "carpooling": "Carpooling",
    "cycling": "Cycling",
    "walking": "Walking",
}
UNIT_LABELS = {"ug/m3": "µg/m³"}

ALL_TABLES = [
    "district",
    "owner",
    "sensor_type",
    "sensor",
    "sensor_reading",
    "technician",
    "intervention",
    "intervention_technician",
    "citizen",
    "citizen_mobility",
    "consultation",
    "participation",
    "vehicle",
    "vehicle_position",
    "trip",
]

# Visible under the header: there are no physical sensors, so every source is named.
DATA_SOURCES = (
    "No physical sensors: real data comes from public sources, the rest is simulated. "
    "**Air:** CAMS model (Copernicus) through [Open-Meteo](https://open-meteo.com/), CC BY 4.0. "
    "**Districts and routes:** © [OpenStreetMap](https://www.openstreetmap.org/copyright) "
    "contributors, [OSRM](https://project-osrm.org). **CO₂ factors:** "
    "[Ember / Our World in Data](https://ourworldindata.org/grapher/carbon-intensity-electricity), "
    "[UK government](https://www.gov.uk/government/publications/"
    "greenhouse-gas-reporting-conversion-factors-2026), "
    "[IEA](https://www.iea.org/reports/global-hydrogen-review-2024), "
    "[Toyota](https://media.toyota.co.uk/wp-content/uploads/sites/5/pdf/230123M-Mirai-Tech-Spec.pdf)."
    " **Simulated:** other sensors, maintenance, citizens, vehicles."
)

# Reference SQL shown in card SQL popovers (mirrors the executed queries)
SQL_AIR_POINTS = """SELECT d.name AS district, s.latitude, s.longitude,
       round(avg(r.value)::numeric, 1) AS pm25
FROM sensor_reading r
JOIN sensor s USING (sensor_id)
JOIN district d USING (district_id)
WHERE s.type_code = 'air_quality'
  AND d.name = ANY(%s)
  AND r.ts > (SELECT max(ts) FROM sensor_reading) - make_interval(days => %s)
GROUP BY d.name, s.sensor_id;"""

SQL_AIR_HOURLY = """SELECT d.name AS district,
       extract(hour FROM r.ts)::int AS hour,
       round(avg(r.value)::numeric, 1) AS pm25
FROM sensor_reading r
JOIN sensor s USING (sensor_id)
JOIN district d USING (district_id)
WHERE s.type_code = 'air_quality'
  AND d.name = ANY(%s)
  AND r.ts > (SELECT max(ts) FROM sensor_reading) - make_interval(days => %s)
GROUP BY 1, 2
ORDER BY 1, 2;"""

SQL_Q1_ZONES = """SELECT *
FROM q1_polluted_zones
WHERE district = ANY(%s);"""

SQL_A1_LAG = """SELECT lag_hours, correlation
FROM a1_traffic_pollution_lag
ORDER BY lag_hours;"""

SQL_Q2_AVAIL = """SELECT *
FROM q2_sensor_availability
WHERE district = ANY(%s);"""

SQL_SENSOR_STATUS = """SELECT s.type_code, s.status, count(*) AS sensor_count
FROM sensor s
JOIN district d USING (district_id)
WHERE d.name = ANY(%s)
GROUP BY 1, 2
ORDER BY 1, 2;"""

SQL_A2_ANOMALIES = """SELECT ts, district, type_code, sensor_id, value, unit, z_score
FROM a2_sensor_anomalies
WHERE district = ANY(%s)
ORDER BY ts DESC
LIMIT 50;"""

SQL_MAINT_NATURE = """SELECT i.nature,
       count(*) AS interventions,
       round(avg(i.duration_min))::int AS mean_duration_min,
       round(avg(i.cost_tnd), 2) AS mean_cost_tnd,
       round(sum(i.co2_reduction_kg), 2) AS co2_reduction_kg
FROM intervention i
JOIN sensor s USING (sensor_id)
JOIN district d USING (district_id)
WHERE d.name = ANY(%s)
GROUP BY i.nature
ORDER BY mean_cost_tnd DESC;"""

SQL_MAINT_MONTHLY = """SELECT date_trunc('month', i.performed_at)::date AS month,
       i.nature,
       count(*) AS interventions,
       count(*) FILTER (WHERE i.ai_verdict = 'approved') AS approved
FROM intervention i
JOIN sensor s USING (sensor_id)
JOIN district d USING (district_id)
WHERE d.name = ANY(%s)
GROUP BY 1, 2
ORDER BY 1, 2;"""

SQL_Q4_SAVINGS = """SELECT *
FROM q4_predictive_savings;"""

SQL_Q3_CITIZENS = """SELECT citizen_id, name, engagement_score, consultations
FROM q3_engaged_citizens
LIMIT 20;"""

SQL_CITIZEN_MOBILITY = """SELECT mode, count(*) AS citizens
FROM citizen_mobility
GROUP BY mode
ORDER BY citizens DESC;"""

SQL_VEHICLE_POSITIONS = """SELECT DISTINCT ON (vp.license_plate)
       vp.license_plate, v.vehicle_type, v.energy, vp.ts, vp.latitude, vp.longitude
FROM vehicle_position vp
JOIN vehicle v USING (license_plate)
ORDER BY vp.license_plate, vp.ts DESC;"""

SQL_ENERGY_SAVINGS = """SELECT v.energy,
       count(*) AS trips,
       round(sum(t.co2_saved_kg), 2) AS co2_saved_kg
FROM trip t
JOIN vehicle v USING (license_plate)
JOIN district o ON o.district_id = t.origin_id
JOIN district d ON d.district_id = t.destination_id
WHERE o.name = ANY(%s) OR d.name = ANY(%s)
GROUP BY v.energy
ORDER BY co2_saved_kg DESC;"""

SQL_Q5_TRIPS = """SELECT *
FROM q5_top_trips
WHERE origin = ANY(%s) OR destination = ANY(%s)
LIMIT 20;"""


# ---------------------------------------------------------------------------
# Cached data helper and callbacks
# ---------------------------------------------------------------------------


@st.cache_data(ttl=60, show_spinner=False)
def run_query(sql: str, params: tuple[Any, ...] | None = None) -> pd.DataFrame:
    return query(sql, params)


def reset_filters() -> None:
    st.session_state.districts = []


def refresh_data() -> None:
    st.cache_data.clear()
    st.toast("Data cache cleared.", icon=":material/refresh:")


def format_tunis_ts(ts: Any, fmt: str = "%d %b %Y, %H:%M") -> str:
    if pd.isna(ts):
        return "Unavailable"
    parsed = pd.Timestamp(ts)
    if parsed.tzinfo is None:
        parsed = parsed.tz_localize(TUNIS_TZ)
    else:
        parsed = parsed.tz_convert(TUNIS_TZ)
    return parsed.strftime(fmt)


def sql_popover(header_extras: Any, sql_text: str, caption: str) -> None:
    with header_extras.popover("SQL", icon=":material/data_object:", type="tertiary"):
        st.caption(caption)
        st.code(sql_text, language="sql")


def build_base_echarts_grid(*, left: int = 8, right: int = 24, top: int = 24, bottom: int = 12):
    return {"left": left, "right": right, "top": top, "bottom": bottom, "containLabel": True}


# ---------------------------------------------------------------------------
# Bootstrap metadata & empty database check
# ---------------------------------------------------------------------------

districts_df = run_query("SELECT name FROM district ORDER BY name")
all_districts: list[str] = districts_df["name"].tolist()
if not all_districts:
    st.warning(
        "Run `uv run python -m src.etl` to load the Neo-Sousse dataset.",
        title="Database is empty",
        icon=":material/database:",
    )
    st.stop()

snapshot_df = run_query("SELECT max(ts) AS max_ts FROM sensor_reading")
max_ts_raw = snapshot_df["max_ts"].iloc[0] if len(snapshot_df) else None
snapshot_label = format_tunis_ts(max_ts_raw)

# ---------------------------------------------------------------------------
# Header toolbar (title, snapshot caption, Filters popover)
# ---------------------------------------------------------------------------

if "districts" in st.session_state:
    current_selection = st.session_state.get("districts") or []
else:
    current_selection = st.query_params.get_all("districts")
active_count = len([d for d in current_selection if d in all_districts])
popover_label = f"Filters ({active_count})" if active_count else "Filters"

with st.container(horizontal=True, vertical_alignment="center"):
    with st.container(gap=None):
        st.title("Neo-Sousse 2030", anchor=False)
        summary_slot = st.empty()
    with st.container(
        horizontal=True,
        horizontal_alignment="right",
        vertical_alignment="center",
        width="content",
        gap="small",
    ):
        with st.popover(
            popover_label,
            icon=":material/tune:",
            size="medium",
            key="filters_popover",
        ):
            selected_raw = st.pills(
                "Districts",
                all_districts,
                selection_mode="multi",
                key="districts",
                bind="query-params",
                help="Leave empty to include all six districts.",
            )
            with st.container(horizontal=True, gap="small"):
                st.button(
                    "Reset filters",
                    icon=":material/restart_alt:",
                    on_click=reset_filters,
                )
                st.button(
                    "Refresh cache",
                    icon=":material/refresh:",
                    on_click=refresh_data,
                )

valid_selected = [d for d in (selected_raw or []) if d in all_districts]
is_filtered = bool(valid_selected) and len(valid_selected) < len(all_districts)
active_districts = valid_selected if valid_selected else all_districts

if is_filtered:
    joined_names = ", ".join(active_districts)
    filter_summary = (
        f"Filtered to {len(active_districts)} of {len(all_districts)} districts: {joined_names}."
    )
else:
    filter_summary = f"Showing all {len(all_districts)} districts."

summary_slot.caption(
    f"Latest reading: {snapshot_label} (Tunis time, real and simulated data). {filter_summary}"
)
st.caption(DATA_SOURCES)

# ---------------------------------------------------------------------------
# KPI row (shared across tabs)
# ---------------------------------------------------------------------------

zones_df = run_query(
    "SELECT * FROM q1_polluted_zones WHERE district = ANY(%s)",
    (active_districts,),
)
pm25_daily_df = run_query(
    """
    SELECT (r.ts AT TIME ZONE 'Africa/Tunis')::date AS day,
           round(avg(r.value)::numeric, 1) AS avg_pm25
    FROM sensor_reading r
    JOIN sensor s USING (sensor_id)
    JOIN district d USING (district_id)
    WHERE s.type_code = 'air_quality'
      AND d.name = ANY(%s)
      AND r.ts > (SELECT max(ts) FROM sensor_reading) - INTERVAL '7 days'
    GROUP BY 1
    ORDER BY 1
    """,
    (active_districts,),
)
availability_df = run_query(
    "SELECT * FROM q2_sensor_availability WHERE district = ANY(%s)",
    (active_districts,),
)
savings_df = run_query("SELECT * FROM q4_predictive_savings")
trips_summary_df = run_query(
    """
    SELECT count(*)::int AS trips,
           coalesce(sum(t.co2_saved_kg), 0)::float AS co2_saved_kg
    FROM trip t
    JOIN district o ON o.district_id = t.origin_id
    JOIN district d ON d.district_id = t.destination_id
    WHERE o.name = ANY(%s) OR d.name = ANY(%s)
    """,
    (active_districts, active_districts),
)

with st.grid(4, min_column_width=190, gap="medium"):
    # KPI 1: Mean PM2.5 (last 24 h)
    if len(zones_df):
        pm25_mean = float(zones_df["avg_pm25"].astype(float).mean())
        pm25_delta = pm25_mean - WHO_PM25_LIMIT
        spark_data = pm25_daily_df["avg_pm25"].astype(float).tolist() or None
        st.metric(
            "Mean PM2.5 (last 24 h)",
            f"{pm25_mean:.1f} µg/m³",
            f"{pm25_delta:+.1f} µg/m³",
            delta_color="inverse",
            delta_description="vs 15 WHO limit",
            chart_data=spark_data,
            chart_type="line",
            icon=":material/air:",
            border=True,
            height="stretch",
            help="Average PM2.5 across selected districts over the latest 24 hours of loaded "
            "readings. Sparkline shows the daily mean over the previous 7 days.",
        )
    else:
        st.metric(
            "Mean PM2.5 (last 24 h)",
            "No data",
            "No readings",
            delta_color="off",
            delta_arrow="off",
            delta_description="vs 15 WHO limit",
            icon=":material/air:",
            border=True,
            height="stretch",
            help="Average PM2.5 across selected districts over the latest 24 hours.",
        )

    # KPI 2: Sensors available (%)
    total_sensors = int(availability_df["sensors"].sum()) if len(availability_df) else 0
    active_sensors = int(availability_df["active"].sum()) if len(availability_df) else 0
    if total_sensors:
        avail_pct = 100.0 * active_sensors / total_sensors
        st.metric(
            "Sensors available",
            f"{avail_pct:.0f}%",
            f"{avail_pct - SLA_AVAILABILITY_PCT:+.1f} pts",
            delta_color="normal",
            delta_description=f"{active_sensors} / {total_sensors} active (90% SLA)",
            icon=":material/sensors:",
            border=True,
            height="stretch",
            help="Share of installed sensors currently in active status for the selected "
            "districts, compared against the 90% service-level target.",
        )
    else:
        st.metric(
            "Sensors available",
            "0%",
            "0 / 0 active",
            delta_color="off",
            delta_arrow="off",
            delta_description="90% SLA target",
            icon=":material/sensors:",
            border=True,
            height="stretch",
            help="Share of installed sensors currently active.",
        )

    # KPI 3: Predictive savings (whole city, latest month)
    if len(savings_df):
        sav_month = pd.Timestamp(savings_df["month"].iloc[0]).strftime("%b %Y")
        sav_val = float(savings_df["savings_tnd"].iloc[0] or 0.0)
        sav_approved = int(savings_df["approved"].iloc[0] or 0)
        sav_total = int(savings_df["interventions"].iloc[0] or 0)
        st.metric(
            f"Predictive savings ({sav_month})",
            f"{sav_val:,.0f} TND",
            f"{sav_approved} / {sav_total} approved",
            delta_color="off",
            delta_arrow="off",
            delta_description="Whole city",
            icon=":material/savings:",
            border=True,
            height="stretch",
            help="Estimated savings from AI-approved predictive interventions in the latest "
            "loaded month: mean curative cost for the same sensor type minus actual cost. "
            "Computed across the whole city (not district-filtered).",
        )
    else:
        st.metric(
            "Predictive savings",
            "0 TND",
            "No data",
            delta_color="off",
            delta_arrow="off",
            delta_description="Whole city",
            icon=":material/savings:",
            border=True,
            height="stretch",
            help="No predictive interventions were found in the latest loaded month.",
        )

    # KPI 4: CO2 saved by trips
    trip_count = int(trips_summary_df["trips"].iloc[0]) if len(trips_summary_df) else 0
    co2_total = float(trips_summary_df["co2_saved_kg"].iloc[0]) if len(trips_summary_df) else 0.0
    st.metric(
        "CO₂ saved by trips",
        f"{co2_total:,.0f} kg",
        f"{trip_count:,} trips",
        delta_color="off",
        delta_arrow="off",
        delta_description="Origin or destination" if is_filtered else "All corridors",
        icon=":material/eco:",
        border=True,
        height="stretch",
        help="Total estimated CO₂ avoided across autonomous-vehicle trips. When districts are "
        "filtered, a trip is included if either its origin or its destination matches.",
    )

# ---------------------------------------------------------------------------
# Five lazy-loaded tabs
# ---------------------------------------------------------------------------

air_tab, sensors_tab, maint_tab, citizens_tab, vehicles_tab = st.tabs(
    [
        ":material/air: Air quality",
        ":material/sensors: Sensors",
        ":material/build: Maintenance",
        ":material/groups: Citizens",
        ":material/directions_bus: Vehicles",
    ],
    key="active_tab",
    on_change="rerun",
)

# === Tab 1: Air quality (Q1, A1) ===
if air_tab.open:
    with air_tab:
        with st.container(horizontal=True, vertical_alignment="center", gap="medium"):
            days = st.segmented_control(
                "Pollution history window",
                [7, 14, 30, 60],
                default=7,
                required=True,
                format_func=lambda d: f"{d}d",
                key="aq_days",
                bind="query-params",
                label_visibility="collapsed",
            )
            st.caption(
                f"History window ({days} days) applies to the map and hourly heatmap. "
                "The priority zones table shows the latest 24 hours; lag analysis uses all data."
            )

        # Compute global color scale maxima BEFORE district filtering so a clean district
        # alone never rescales to look crimson.
        global_scale_df = run_query(
            """
            SELECT coalesce(max(sensor_avg), 0)::float AS max_sensor_avg,
                   coalesce(max(hourly_avg), 0)::float AS max_hourly_avg
            FROM (
                SELECT avg(r.value) AS sensor_avg, NULL::float AS hourly_avg
                FROM sensor_reading r JOIN sensor s USING (sensor_id)
                WHERE s.type_code = 'air_quality'
                  AND r.ts > (SELECT max(ts) FROM sensor_reading) - make_interval(days => %s)
                GROUP BY s.sensor_id
                UNION ALL
                SELECT NULL::float, avg(r.value)
                FROM sensor_reading r JOIN sensor s USING (sensor_id)
                WHERE s.type_code = 'air_quality'
                  AND r.ts > (SELECT max(ts) FROM sensor_reading) - make_interval(days => %s)
                GROUP BY s.district_id, extract(hour FROM r.ts)
            ) t
            """,
            (days, days),
        )
        global_sensor_max = max(35.0, float(global_scale_df["max_sensor_avg"].iloc[0]))
        global_hourly_max = max(35.0, float(global_scale_df["max_hourly_avg"].iloc[0]))

        points_df = run_query(
            """
            SELECT d.name AS district, s.latitude, s.longitude,
                   round(avg(r.value)::numeric, 1) AS pm25
            FROM sensor_reading r
            JOIN sensor s USING (sensor_id)
            JOIN district d USING (district_id)
            WHERE s.type_code = 'air_quality'
              AND d.name = ANY(%s)
              AND r.ts > (SELECT max(ts) FROM sensor_reading) - make_interval(days => %s)
            GROUP BY d.name, s.sensor_id
            """,
            (active_districts, days),
        )
        hourly_df = run_query(
            """
            SELECT d.name AS district,
                   extract(hour FROM r.ts)::int AS hour_num,
                   round(avg(r.value)::numeric, 1) AS pm25
            FROM sensor_reading r
            JOIN sensor s USING (sensor_id)
            JOIN district d USING (district_id)
            WHERE s.type_code = 'air_quality'
              AND d.name = ANY(%s)
              AND r.ts > (SELECT max(ts) FROM sensor_reading) - make_interval(days => %s)
            GROUP BY 1, 2
            ORDER BY 1, 2
            """,
            (active_districts, days),
        )

        map_col, heat_col = st.columns(2)
        with map_col.card(
            "PM2.5 spatial distribution",
            icon=":material/map:",
            caption=f"Last {days} days, fixed citywide scale (0 to {global_sensor_max:.0f} µg/m³)",
            help="Color scale is locked across the whole city before district filtering so "
            "lower-pollution districts do not appear falsely elevated. PM2.5 values come from "
            "the CAMS model (~11 km grid), so neighboring districts can share values. Basemap "
            "tiles require an internet connection.",
        ) as card:
            sql_popover(card.header_extras, SQL_AIR_POINTS, "Query behind PM2.5 spatial map")
            if len(points_df):
                map_data = points_df.copy()
                map_data["pm25"] = map_data["pm25"].astype(float)
                map_data["vs_who"] = map_data["pm25"] - WHO_PM25_LIMIT
                fig_map = px.density_map(
                    map_data,
                    lat="latitude",
                    lon="longitude",
                    z="pm25",
                    radius=28,
                    color_continuous_scale=SEQUENTIAL_SCALE,
                    range_color=(0, global_sensor_max),
                    center=MAP_CENTER,
                    zoom=MAP_ZOOM,
                    map_style=MAP_STYLE,
                    custom_data=["district", "pm25", "vs_who"],
                )
                fig_map.update_traces(
                    hovertemplate=(
                        "<b>%{customdata[0]}</b><br>"
                        "Avg PM2.5: %{customdata[1]:.1f} µg/m³<br>"
                        "vs WHO 15 µg/m³: %{customdata[2]:+.1f} µg/m³"
                        "<extra></extra>"
                    )
                )
                fig_map.add_trace(
                    go.Scattermap(
                        lat=map_data["latitude"],
                        lon=map_data["longitude"],
                        mode="markers",
                        marker={"size": 7, "color": "#14212B", "opacity": 0.65},
                        customdata=map_data[["district", "pm25", "vs_who"]].to_numpy(),
                        hovertemplate=(
                            "<b>%{customdata[0]}</b><br>"
                            "Avg PM2.5: %{customdata[1]:.1f} µg/m³<br>"
                            "vs WHO 15 µg/m³: %{customdata[2]:+.1f} µg/m³"
                            "<extra></extra>"
                        ),
                        showlegend=False,
                    )
                )
                fig_map.update_layout(
                    margin={"l": 0, "r": 0, "t": 0, "b": 0},
                    coloraxis_colorbar={
                        "title": "µg/m³",
                        "thickness": 12,
                        "len": 0.72,
                    },
                )
                st.plotly_chart(
                    fig_map,
                    height=340,
                    config={"displayModeBar": False},
                    alt=(
                        f"PM2.5 density map over Sousse for the last {days} days on a fixed "
                        f"0 to {global_sensor_max:.0f} µg/m³ citywide scale."
                    ),
                )
                st.caption(
                    "Dots mark sensor sites; values under 10 µg/m³ appear pale sand on the "
                    f"0 to {global_sensor_max:.0f} µg/m³ scale (Carto Positron basemap)."
                )
            else:
                st.info("No air quality readings match the current filter.")

        with heat_col.card(
            "PM2.5 by hour of day",
            icon=":material/schedule:",
            caption=f"Mean µg/m³ across last {days} days (Tunis time)",
            help="Hours are in Africa/Tunis local time. Color scale is shared with the spatial "
            "map and locked citywide.",
        ) as card:
            sql_popover(card.header_extras, SQL_AIR_HOURLY, "Query behind hourly PM2.5 heatmap")
            if len(hourly_df):
                hm = hourly_df.copy()
                hm["pm25"] = hm["pm25"].astype(float)
                district_order = (
                    hm.groupby("district")["pm25"].mean().sort_values(ascending=True).index.tolist()
                )
                hm["hour_label"] = hm["hour_num"].map(lambda h: f"{int(h):02d}h")
                hours_order = [f"{h:02d}h" for h in range(24)]
                hm_spec = {
                    "dataset": {"source": hm[["hour_label", "district", "pm25"]]},
                    "tooltip": {
                        "position": "top",
                        "formatter": "{@district} at {@hour_label}: {@pm25} µg/m³",
                    },
                    "grid": {"left": 8, "right": 16, "top": 12, "bottom": 58, "containLabel": True},
                    "xAxis": {
                        "type": "category",
                        "data": hours_order,
                        "splitArea": {"show": True},
                        "axisLabel": {"interval": 2},
                        "axisTick": {"show": False},
                    },
                    "yAxis": {
                        "type": "category",
                        "data": district_order,
                        "splitArea": {"show": True},
                        "axisTick": {"show": False},
                    },
                    "visualMap": {
                        "min": 0,
                        "max": round(global_hourly_max, 1),
                        "dimension": 2,
                        "calculable": False,
                        "orient": "horizontal",
                        "left": "center",
                        "bottom": 0,
                        "itemWidth": 12,
                        "itemHeight": 180,
                        "text": [f"{global_hourly_max:.0f} µg/m³", "0"],
                        "inRange": {"color": SEQUENTIAL_SCALE},
                    },
                    "series": [
                        {
                            "name": "Mean PM2.5",
                            "type": "heatmap",
                            "encode": {"x": "hour_label", "y": "district", "value": "pm25"},
                            "emphasis": {
                                "itemStyle": {"borderColor": "#14212B", "borderWidth": 1}
                            },
                        }
                    ],
                }
                district_word = "district" if len(district_order) == 1 else "districts"
                st.echarts_chart(
                    hm_spec,
                    height=340,
                    alt=(
                        f"Hourly PM2.5 heatmap for {len(district_order)} Sousse {district_word} "
                        f"over the last {days} days on a 0 to {global_hourly_max:.0f} µg/m³ scale."
                    ),
                )
                st.caption(
                    f"Shared citywide scale: 0 to {global_hourly_max:.0f} µg/m³ "
                    "(Africa/Tunis local hour)."
                )
            else:
                st.info("No hourly air quality readings match the current filter.")

        zones_col, lag_col = st.columns(2)
        with zones_col.card(
            "Priority zones (last 24 h)",
            icon=":material/priority_high:",
            caption="Compared against the WHO 24-hour guideline (15 µg/m³)",
            help="View q1_polluted_zones filtered by selected districts.",
        ) as card:
            sql_popover(card.header_extras, SQL_Q1_ZONES, "View: q1_polluted_zones")
            if len(zones_df):
                global_q1_df = run_query(
                    "SELECT max(avg_pm25)::float AS max_val FROM q1_polluted_zones"
                )
                q1_max = max(35.0, float(global_q1_df["max_val"].iloc[0] or 35.0))
                z_tbl = zones_df.copy()
                z_tbl["avg_pm25"] = z_tbl["avg_pm25"].astype(float)
                z_tbl["max_pm25"] = z_tbl["max_pm25"].astype(float)
                z_tbl["vs_who"] = z_tbl["avg_pm25"] - WHO_PM25_LIMIT
                z_tbl["status"] = z_tbl["avg_pm25"].map(
                    lambda v: "Above WHO" if v > WHO_PM25_LIMIT else "Within limit"
                )
                st.dataframe(
                    z_tbl,
                    hide_index=True,
                    height="auto",
                    column_config={
                        "district": st.column_config.TextColumn("District", pinned=True),
                        "avg_pm25": st.column_config.ProgressColumn(
                            "Mean PM2.5 (µg/m³)",
                            min_value=0.0,
                            max_value=q1_max,
                            format="%.1f",
                        ),
                        "max_pm25": st.column_config.NumberColumn(
                            "Peak PM2.5 (µg/m³)", format="%.1f"
                        ),
                        "vs_who": st.column_config.NumberColumn(
                            "vs WHO limit", format="%+.1f µg/m³"
                        ),
                        "status": st.column_config.TextColumn("WHO status"),
                    },
                    alt=(
                        "Priority zones ranked by mean PM2.5 over the last 24 hours, with "
                        "explicit WHO limit status."
                    ),
                )
            else:
                st.info("No air quality readings available for the last 24 hours.")

        with lag_col.card(
            "Traffic to pollution lag",
            icon=":material/timeline:",
            caption="Whole city — real PM2.5 vs simulated traffic (no causal claim)",
            help="Pearson correlation between hourly traffic flow and PM2.5 shifted by 0 to 4 "
            "hours (view a1_traffic_pollution_lag). Compares CAMS/Open-Meteo PM2.5 against "
            "simulated traffic counts, so no causal conclusion can be drawn without real traffic "
            "counts.",
        ) as card:
            sql_popover(card.header_extras, SQL_A1_LAG, "View: a1_traffic_pollution_lag")
            lag_df = run_query("SELECT * FROM a1_traffic_pollution_lag ORDER BY lag_hours")
            if len(lag_df):
                lag_plot = lag_df.copy()
                lag_plot["lag_hours"] = lag_plot["lag_hours"].astype(int)
                lag_plot["correlation"] = lag_plot["correlation"].astype(float)
                peak_lag = int(lag_plot.loc[lag_plot["correlation"].idxmax(), "lag_hours"])
                peak_val = float(lag_plot["correlation"].max())
                min_val = float(lag_plot["correlation"].min())
                y_min = min(0.0, round(min_val - 0.05, 1))
                y_max = 1.0 if peak_val > 0.25 else max(0.2, round(peak_val * 1.5, 1))
                lag_plot["lag_label"] = lag_plot["lag_hours"].map(lambda h: f"{h} h")
                lag_plot["Peak lag"] = lag_plot.apply(
                    lambda r: r["correlation"] if r["lag_hours"] == peak_lag else None, axis=1
                )
                lag_plot["Other lags"] = lag_plot.apply(
                    lambda r: r["correlation"] if r["lag_hours"] != peak_lag else None, axis=1
                )
                lag_spec = {
                    "dataset": {
                        "source": lag_plot[["lag_label", "correlation", "Peak lag", "Other lags"]]
                    },
                    "legend": {"top": 0, "left": 0, "icon": "roundRect", "itemWidth": 10},
                    "tooltip": {
                        "trigger": "axis",
                        "axisPointer": {"type": "shadow"},
                        "formatter": "Lag {@lag_label}: r = {@correlation}",
                    },
                    "grid": build_base_echarts_grid(left=12, right=20, top=56, bottom=40),
                    "xAxis": {
                        "type": "category",
                        "axisTick": {"show": False},
                        "name": "Delay after traffic",
                        "nameLocation": "middle",
                        "nameGap": 26,
                    },
                    "yAxis": {
                        "type": "value",
                        "min": y_min,
                        "max": y_max,
                        "name": f"r (scale to {y_max:.1f})" if y_max < 1.0 else "r",
                        "nameLocation": "end",
                        "nameGap": 12,
                        "axisLabel": {"formatter": "%.2f" if y_max < 1.0 else "%.1f"},
                    },
                    "series": [
                        {
                            "name": f"Peak lag ({peak_lag} h)",
                            "type": "bar",
                            "stack": "lag",
                            "barWidth": "48%",
                            "itemStyle": {"color": BRAND_PRIMARY},
                            "label": {
                                "show": True,
                                "position": "top",
                                "formatter": "%.3f",
                            },
                            "encode": {"x": "lag_label", "y": "Peak lag"},
                        },
                        {
                            "name": "Other lags",
                            "type": "bar",
                            "stack": "lag",
                            "barWidth": "48%",
                            "itemStyle": {"color": MUTED_BAR},
                            "label": {
                                "show": True,
                                "position": "top",
                                "formatter": "%.3f",
                            },
                            "encode": {"x": "lag_label", "y": "Other lags"},
                        },
                    ],
                }
                st.echarts_chart(
                    lag_spec,
                    height=290,
                    alt=(
                        f"Traffic to PM2.5 lag correlation peaks at {peak_lag} hours "
                        f"(r = {peak_val:.3f}) across the whole city."
                    ),
                )
            else:
                st.info("No lag correlation rows available.")

# === Tab 2: Sensors (Q2, A2) ===
if sensors_tab.open:
    with sensors_tab:
        avail_col, status_col = st.columns(2)
        with avail_col.card(
            "Availability by district",
            icon=":material/analytics:",
            caption="Active sensors as a share of installed units (90% SLA target)",
            help="View q2_sensor_availability filtered by selected districts.",
        ) as card:
            sql_popover(card.header_extras, SQL_Q2_AVAIL, "View: q2_sensor_availability")
            if len(availability_df):
                av_plot = availability_df.copy()
                av_plot["availability_pct"] = av_plot["availability_pct"].astype(float)
                av_plot["active"] = av_plot["active"].astype(int)
                av_plot["sensors"] = av_plot["sensors"].astype(int)
                av_plot = av_plot.sort_values(["availability_pct", "district"], ascending=True)
                av_height = max(260, 72 + 34 * len(av_plot))
                av_spec = {
                    "dataset": {
                        "source": av_plot[["district", "availability_pct", "active", "sensors"]]
                    },
                    "tooltip": {
                        "trigger": "axis",
                        "axisPointer": {"type": "shadow"},
                        "formatter": (
                            "{@district}: {@availability_pct}% ({@active} / {@sensors} active)"
                        ),
                    },
                    "grid": build_base_echarts_grid(left=8, right=46, top=28, bottom=12),
                    "xAxis": {
                        "type": "value",
                        "min": 0,
                        "max": 100,
                        "axisLabel": {"formatter": "%.0f%%"},
                    },
                    "yAxis": {
                        "type": "category",
                        "axisTick": {"show": False},
                    },
                    "series": [
                        {
                            "name": "Availability",
                            "type": "bar",
                            "barMaxWidth": 28,
                            "itemStyle": {"color": BRAND_PRIMARY},
                            "label": {
                                "show": True,
                                "position": "right",
                                "formatter": "%.1f%%",
                            },
                            "markLine": {
                                "silent": True,
                                "symbol": ["none", "none"],
                                "lineStyle": {
                                    "color": SEMANTIC_ORANGE,
                                    "type": "dashed",
                                    "width": 1.5,
                                },
                                "label": {
                                    "formatter": "90% SLA",
                                    "position": "end",
                                },
                                "data": [{"xAxis": SLA_AVAILABILITY_PCT}],
                            },
                            "encode": {"x": "availability_pct", "y": "district"},
                        }
                    ],
                }
                st.echarts_chart(
                    av_spec,
                    height=av_height,
                    alt=(
                        "Horizontal bar chart of sensor availability percentage by district "
                        "with a dashed 90% SLA target line."
                    ),
                )
            else:
                st.info("No sensor records match the current filter.")

        with status_col.card(
            "Status by sensor type",
            icon=":material/layers:",
            caption="Operational state counts for the selected districts",
            help="Counts grouped by sensor type and operational status.",
        ) as card:
            sql_popover(card.header_extras, SQL_SENSOR_STATUS, "Query behind sensor status mix")
            status_df = run_query(
                """
                SELECT s.type_code, s.status, count(*)::int AS sensor_count
                FROM sensor s
                JOIN district d USING (district_id)
                WHERE d.name = ANY(%s)
                GROUP BY 1, 2
                ORDER BY 1, 2
                """,
                (active_districts,),
            )
            if len(status_df):
                st_wide = (
                    status_df.assign(
                        sensor_type=status_df["type_code"].map(SENSOR_TYPE_LABELS),
                        status_label=status_df["status"].map(SENSOR_STATUS_LABELS),
                    )
                    .pivot_table(
                        index="sensor_type",
                        columns="status_label",
                        values="sensor_count",
                        aggfunc="sum",
                        fill_value=0,
                    )
                    .reset_index()
                )
                for col in ("Active", "Maintenance", "Out of service"):
                    if col not in st_wide.columns:
                        st_wide[col] = 0
                st_wide["_total"] = (
                    st_wide["Active"] + st_wide["Maintenance"] + st_wide["Out of service"]
                )
                st_wide = st_wide.sort_values(["_total", "sensor_type"], ascending=True)
                st_plot = st_wide[["sensor_type", "Active", "Maintenance", "Out of service"]].copy()
                # Replace 0 with None so zero-count segments omit cluttered labels.
                for col in ("Active", "Maintenance", "Out of service"):
                    st_plot[col] = st_plot[col].where(st_plot[col] > 0, None)
                st_height = max(260, 72 + 34 * len(st_plot))
                st_spec = {
                    "dataset": {"source": st_plot},
                    "legend": {"top": 0, "left": 0, "icon": "roundRect", "itemWidth": 10},
                    "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}},
                    "grid": build_base_echarts_grid(left=8, right=20, top=36, bottom=12),
                    "xAxis": {"type": "value", "minInterval": 1},
                    "yAxis": {"type": "category", "axisTick": {"show": False}},
                    "series": [
                        {
                            "name": "Active",
                            "type": "bar",
                            "stack": "status",
                            "barMaxWidth": 28,
                            "itemStyle": {"color": SEMANTIC_GREEN},
                            "label": {"show": True, "position": "inside", "color": "#FFFFFF"},
                            "encode": {"x": "Active", "y": "sensor_type"},
                        },
                        {
                            "name": "Maintenance",
                            "type": "bar",
                            "stack": "status",
                            "barMaxWidth": 28,
                            "itemStyle": {"color": SEMANTIC_AMBER},
                            "label": {"show": True, "position": "inside", "color": "#FFFFFF"},
                            "encode": {"x": "Maintenance", "y": "sensor_type"},
                        },
                        {
                            "name": "Out of service",
                            "type": "bar",
                            "stack": "status",
                            "barMaxWidth": 28,
                            "itemStyle": {"color": SEMANTIC_RED},
                            "label": {"show": True, "position": "inside", "color": "#FFFFFF"},
                            "encode": {"x": "Out of service", "y": "sensor_type"},
                        },
                    ],
                }
                st.echarts_chart(
                    st_spec,
                    height=st_height,
                    alt=(
                        "Stacked bar chart showing active, maintenance, and out-of-service "
                        "sensor counts by sensor type."
                    ),
                )
            else:
                st.info("No sensors match the current filter.")

        anom_count_df = run_query(
            "SELECT count(*)::int AS total FROM a2_sensor_anomalies WHERE district = ANY(%s)",
            (active_districts,),
        )
        total_anomalies = int(anom_count_df["total"].iloc[0]) if len(anom_count_df) else 0
        anomalies_df = run_query(
            """
            SELECT * FROM a2_sensor_anomalies
            WHERE district = ANY(%s)
            ORDER BY ts DESC
            LIMIT %s
            """,
            (active_districts, ANOMALY_LIMIT),
        )
        with st.card(
            "Abnormal readings",
            icon=":material/warning:",
            caption=f"Showing {len(anomalies_df)} of {total_anomalies} readings exceeding ±3σ",
            help="Readings more than 3 standard deviations away from that sensor's typical "
            "value at the same hour of day (view a2_sensor_anomalies).",
        ) as card:
            sql_popover(card.header_extras, SQL_A2_ANOMALIES, "View: a2_sensor_anomalies")
            if len(anomalies_df):
                anom_tbl = anomalies_df.copy()
                anom_tbl["z_score"] = anom_tbl["z_score"].astype(float)
                anom_tbl["value_num"] = anom_tbl["value"].astype(float)
                anom_tbl["sensor_type"] = anom_tbl["type_code"].map(
                    lambda c: SENSOR_TYPE_LABELS.get(c, c)
                )
                anom_tbl["sensor_short"] = anom_tbl["sensor_id"].astype(str).str[:8]
                anom_tbl["reading"] = anom_tbl.apply(
                    lambda r: f"{r['value_num']:.1f} {UNIT_LABELS.get(r['unit'], r['unit'])}",
                    axis=1,
                )
                anom_tbl["severity"] = anom_tbl["z_score"].abs().map(
                    lambda z: "Extreme" if z >= 5.0 else "High"
                )
                display_anom = anom_tbl[
                    [
                        "ts",
                        "district",
                        "sensor_type",
                        "sensor_short",
                        "reading",
                        "z_score",
                        "severity",
                    ]
                ]
                st.dataframe(
                    display_anom,
                    hide_index=True,
                    column_config={
                        "ts": st.column_config.DatetimeColumn(
                            "Timestamp (Tunis)",
                            format="D MMM YYYY, HH:mm",
                            timezone=TUNIS_TZ,
                        ),
                        "district": st.column_config.TextColumn("District"),
                        "sensor_type": st.column_config.TextColumn("Sensor type"),
                        "sensor_short": st.column_config.TextColumn(
                            "Sensor ID", help="First 8 characters of sensor UUID."
                        ),
                        "reading": st.column_config.TextColumn("Reading"),
                        "z_score": st.column_config.NumberColumn("Deviation", format="%+.1f σ"),
                        "severity": st.column_config.TextColumn(
                            "Severity", help="High: 3σ to 5σ. Extreme: 5σ or above."
                        ),
                    },
                    alt=(
                        f"Abnormal sensor readings exceeding 3 standard deviations, showing "
                        f"{len(display_anom)} of {total_anomalies}."
                    ),
                )
            else:
                st.info(
                    "No readings exceed ±3σ for the selected districts.",
                    icon=":material/check_circle:",
                )

# === Tab 3: Maintenance (Q4) ===
if maint_tab.open:
    with maint_tab:
        maint_nature_df = run_query(
            """
            SELECT i.nature,
                   count(*)::int AS interventions,
                   round(avg(i.duration_min))::int AS mean_duration_min,
                   round(avg(i.cost_tnd), 2)::float AS mean_cost_tnd,
                   round(sum(i.co2_reduction_kg), 2)::float AS co2_reduction_kg
            FROM intervention i
            JOIN sensor s USING (sensor_id)
            JOIN district d USING (district_id)
            WHERE d.name = ANY(%s)
            GROUP BY i.nature
            ORDER BY mean_cost_tnd DESC
            """,
            (active_districts,),
        )
        maint_monthly_df = run_query(
            """
            SELECT date_trunc('month', i.performed_at)::date AS month,
                   i.nature,
                   count(*)::int AS interventions,
                   count(*) FILTER (WHERE i.ai_verdict = 'approved')::int AS approved
            FROM intervention i
            JOIN sensor s USING (sensor_id)
            JOIN district d USING (district_id)
            WHERE d.name = ANY(%s)
            GROUP BY 1, 2
            ORDER BY 1, 2
            """,
            (active_districts,),
        )

        cost_col, trend_col = st.columns(2)
        with cost_col.card(
            "Mean cost by nature",
            icon=":material/payments:",
            caption="Filtered districts — average intervention cost (TND)",
            help="Lower average predictive cost relative to curative underpins the Q4 savings "
            "calculation.",
        ) as card:
            sql_popover(card.header_extras, SQL_MAINT_NATURE, "Query behind maintenance cost")
            if len(maint_nature_df):
                mn_plot = maint_nature_df.copy()
                mn_plot["nature_label"] = mn_plot["nature"].map(
                    lambda n: NATURE_LABELS.get(n, n)
                )
                mn_plot = mn_plot.sort_values("mean_cost_tnd", ascending=True)
                cost_spec = {
                    "dataset": {"source": mn_plot[["nature_label", "mean_cost_tnd"]]},
                    "tooltip": {
                        "trigger": "axis",
                        "axisPointer": {"type": "shadow"},
                        "valueFormatter": "%,.2f TND",
                    },
                    "grid": build_base_echarts_grid(left=8, right=64, top=20, bottom=12),
                    "xAxis": {"type": "value", "axisLabel": {"formatter": "%,.0f"}},
                    "yAxis": {"type": "category", "axisTick": {"show": False}},
                    "series": [
                        {
                            "name": "Mean cost (TND)",
                            "type": "bar",
                            "barMaxWidth": 34,
                            "itemStyle": {"color": BRAND_PRIMARY},
                            "label": {
                                "show": True,
                                "position": "right",
                                "formatter": "%,.0f TND",
                            },
                            "encode": {"x": "mean_cost_tnd", "y": "nature_label"},
                        }
                    ],
                }
                st.echarts_chart(
                    cost_spec,
                    height=280,
                    alt=(
                        "Horizontal bar chart comparing mean intervention cost in TND across "
                        "curative, corrective, and predictive maintenance."
                    ),
                )
            else:
                st.info("No maintenance interventions match the current filter.")

        with trend_col.card(
            "Monthly intervention trend",
            icon=":material/bar_chart:",
            caption="Filtered districts — volume by nature and AI-approved predictive",
            help="All loaded months in the intervention table.",
        ) as card:
            sql_popover(card.header_extras, SQL_MAINT_MONTHLY, "Query behind monthly trend")
            if len(maint_monthly_df):
                mm = maint_monthly_df.copy()
                mm["month_dt"] = pd.to_datetime(mm["month"])
                month_index = sorted(mm["month_dt"].unique())
                month_labels = [pd.Timestamp(m).strftime("%b %Y") for m in month_index]
                piv = (
                    mm.assign(nature_label=mm["nature"].map(NATURE_LABELS))
                    .pivot_table(
                        index="month_dt",
                        columns="nature_label",
                        values="interventions",
                        aggfunc="sum",
                        fill_value=0,
                    )
                    .reindex(month_index, fill_value=0)
                )
                approved_pred = (
                    mm[mm["nature"] == "predictive"]
                    .groupby("month_dt")["approved"]
                    .sum()
                    .reindex(month_index, fill_value=0)
                )
                trend_df = pd.DataFrame({"month": month_labels})
                for col in ("Predictive", "Corrective", "Curative"):
                    trend_df[col] = (
                        piv[col].astype(int).tolist() if col in piv.columns else [0] * len(piv)
                    )
                trend_df["Approved predictive"] = approved_pred.astype(int).tolist()

                trend_spec = {
                    "dataset": {"source": trend_df},
                    "legend": {"top": 0, "left": 0, "icon": "roundRect", "itemWidth": 10},
                    "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}},
                    "grid": build_base_echarts_grid(left=8, right=16, top=36, bottom=12),
                    "xAxis": {"type": "category", "axisTick": {"show": False}},
                    "yAxis": {"type": "value", "minInterval": 1},
                    "series": [
                        {
                            "name": "Predictive",
                            "type": "bar",
                            "stack": "total",
                            "barMaxWidth": 36,
                            "itemStyle": {"color": BRAND_PRIMARY},
                            "encode": {"x": "month", "y": "Predictive"},
                        },
                        {
                            "name": "Corrective",
                            "type": "bar",
                            "stack": "total",
                            "barMaxWidth": 36,
                            "itemStyle": {"color": SLATE_BAR},
                            "encode": {"x": "month", "y": "Corrective"},
                        },
                        {
                            "name": "Curative",
                            "type": "bar",
                            "stack": "total",
                            "barMaxWidth": 36,
                            "itemStyle": {"color": "#B45309"},
                            "encode": {"x": "month", "y": "Curative"},
                        },
                        {
                            "name": "Approved predictive",
                            "type": "line",
                            "showSymbol": True,
                            "symbolSize": 7,
                            "lineStyle": {"width": 2, "color": SEMANTIC_GREEN},
                            "itemStyle": {"color": SEMANTIC_GREEN},
                            "encode": {"x": "month", "y": "Approved predictive"},
                        },
                    ],
                }
                st.echarts_chart(
                    trend_spec,
                    height=280,
                    alt=(
                        "Monthly maintenance interventions stacked by nature with a line "
                        "tracking AI-approved predictive interventions."
                    ),
                )
            else:
                st.info("No monthly intervention data matches the current filter.")

        table_col, sav_col = st.columns([3, 2])
        with table_col.card(
            "Interventions by nature",
            icon=":material/table_chart:",
            caption="Filtered districts — summary of duration, cost, and CO₂ avoided",
            help="Aggregated directly from intervention joined to sensor and district.",
        ) as card:
            sql_popover(card.header_extras, SQL_MAINT_NATURE, "Query behind summary table")
            if len(maint_nature_df):
                mn_tbl = maint_nature_df.copy()
                mn_tbl["nature"] = mn_tbl["nature"].map(lambda n: NATURE_LABELS.get(n, n))
                st.dataframe(
                    mn_tbl,
                    hide_index=True,
                    height="auto",
                    column_config={
                        "nature": st.column_config.TextColumn("Nature", pinned=True),
                        "interventions": st.column_config.NumberColumn("Count", format="%,d"),
                        "mean_duration_min": st.column_config.NumberColumn(
                            "Mean duration", format="%,d min"
                        ),
                        "mean_cost_tnd": st.column_config.NumberColumn(
                            "Mean cost", format="%,.2f TND"
                        ),
                        "co2_reduction_kg": st.column_config.NumberColumn(
                            "CO₂ avoided", format="%,.1f kg"
                        ),
                    },
                    alt="Maintenance intervention counts, mean duration, mean cost, and CO₂ "
                    "avoided grouped by nature.",
                )
            else:
                st.info("No maintenance records match the current filter.")

        with sav_col.card(
            "Predictive savings breakdown",
            icon=":material/savings:",
            caption="Whole city — AI-approved predictive interventions (latest month)",
            help="Savings equal the mean curative cost for the same sensor type minus the "
            "actual predictive cost. Only AI-approved interventions count toward savings.",
        ) as card:
            sql_popover(card.header_extras, SQL_Q4_SAVINGS, "View: q4_predictive_savings")
            if len(savings_df):
                s_row = savings_df.iloc[0]
                sav_month_full = pd.Timestamp(s_row["month"]).strftime("%B %Y")
                total_pred = int(s_row["interventions"] or 0)
                approved_cnt = int(s_row["approved"] or 0)
                rejected_cnt = max(0, total_pred - approved_cnt)
                approval_rate = (100.0 * approved_cnt / total_pred) if total_pred else 0.0
                sav_amount = float(s_row["savings_tnd"] or 0.0)
                st.table(
                    {
                        "Reporting month": sav_month_full,
                        "Predictive interventions": f"{total_pred:,}",
                        "AI-approved": f"{approved_cnt:,} ({approval_rate:.0f}%)",
                        "AI-rejected (excluded)": f"{rejected_cnt:,}",
                        "Estimated savings": f"{sav_amount:,.2f} TND",
                        "Scope": "Whole city",
                        "Formula": "Mean curative cost (same type) minus actual cost",
                    },
                    border="horizontal",
                    alt="Key-value breakdown of current-month whole-city predictive maintenance "
                    "savings.",
                )
            else:
                st.info("No predictive interventions in the latest loaded month.")

# === Tab 4: Citizens (Q3) ===
if citizens_tab.open:
    with citizens_tab:
        citizens_df = run_query("SELECT * FROM q3_engaged_citizens LIMIT 20")
        mobility_df = run_query(
            """
            SELECT mode, count(*)::int AS citizens
            FROM citizen_mobility
            GROUP BY mode
            ORDER BY citizens DESC
            """
        )

        eng_col, mob_col = st.columns(2)
        with eng_col.card(
            "Top 15 engagement scores",
            icon=":material/leaderboard:",
            caption="Whole city — fictional citizen profiles (0 to 100 scale)",
            help="View q3_engaged_citizens ordered by engagement_score and consultations.",
        ) as card:
            sql_popover(card.header_extras, SQL_Q3_CITIZENS, "View: q3_engaged_citizens")
            if len(citizens_df):
                top15 = citizens_df.head(15).copy()
                top15["engagement_score"] = top15["engagement_score"].astype(float)
                top15["consultations"] = top15["consultations"].astype(int)
                dup_names = set(top15["name"][top15["name"].duplicated(keep=False)])
                top15["display_name"] = top15.apply(
                    lambda r: (
                        f"{r['name']} (#{int(r['citizen_id'])})"
                        if r["name"] in dup_names
                        else r["name"]
                    ),
                    axis=1,
                )
                top15 = top15.sort_values(["engagement_score", "citizen_id"], ascending=True)
                eng_spec = {
                    "dataset": {
                        "source": top15[["display_name", "engagement_score", "consultations"]]
                    },
                    "tooltip": {
                        "trigger": "axis",
                        "axisPointer": {"type": "shadow"},
                        "formatter": (
                            "{@display_name}: {@engagement_score} / 100 "
                            "({@consultations} consultations)"
                        ),
                    },
                    "grid": build_base_echarts_grid(left=8, right=40, top=16, bottom=12),
                    "xAxis": {"type": "value", "min": 0, "max": 100},
                    "yAxis": {"type": "category", "axisTick": {"show": False}},
                    "series": [
                        {
                            "name": "Engagement score",
                            "type": "bar",
                            "barMaxWidth": 18,
                            "itemStyle": {"color": BRAND_PRIMARY},
                            "label": {"show": True, "position": "right", "formatter": "%.1f"},
                            "encode": {"x": "engagement_score", "y": "display_name"},
                        }
                    ],
                }
                st.echarts_chart(
                    eng_spec,
                    height=400,
                    alt="Horizontal bar chart of the 15 highest citizen engagement scores "
                    "across the city.",
                )
            else:
                st.info("No citizen profiles available.")

        with mob_col.card(
            "Mobility mode adoption",
            icon=":material/directions_bike:",
            caption="Whole city — reported transport modes (multiple per citizen)",
            help="Counts from citizen_mobility. One citizen can report more than one mode.",
        ) as card:
            sql_popover(card.header_extras, SQL_CITIZEN_MOBILITY, "Query behind mobility modes")
            if len(mobility_df):
                mob_plot = mobility_df.copy()
                mob_plot["mode_label"] = mob_plot["mode"].map(lambda m: MOBILITY_LABELS.get(m, m))
                mob_plot = mob_plot.sort_values("citizens", ascending=True)
                mob_spec = {
                    "dataset": {"source": mob_plot[["mode_label", "citizens"]]},
                    "tooltip": {
                        "trigger": "axis",
                        "axisPointer": {"type": "shadow"},
                        "valueFormatter": "%,d citizens",
                    },
                    "grid": build_base_echarts_grid(left=8, right=40, top=16, bottom=12),
                    "xAxis": {"type": "value", "minInterval": 1},
                    "yAxis": {"type": "category", "axisTick": {"show": False}},
                    "series": [
                        {
                            "name": "Citizens",
                            "type": "bar",
                            "barMaxWidth": 34,
                            "itemStyle": {"color": "#0F766E"},
                            "label": {"show": True, "position": "right", "formatter": "%,d"},
                            "encode": {"x": "citizens", "y": "mode_label"},
                        }
                    ],
                }
                st.echarts_chart(
                    mob_spec,
                    height=400,
                    alt="Horizontal bar chart showing how many citizens report each mobility "
                    "mode.",
                )
            else:
                st.info("No citizen mobility records available.")

        with st.card(
            "Most engaged citizens (top 20)",
            icon=":material/groups:",
            caption="Whole city — fictional citizen profiles",
            help="Citizen records are fictional and not district-assigned in the schema.",
        ) as card:
            sql_popover(card.header_extras, SQL_Q3_CITIZENS, "View: q3_engaged_citizens")
            if len(citizens_df):
                c_tbl = citizens_df.copy()
                c_tbl["engagement_score"] = c_tbl["engagement_score"].astype(float)
                c_tbl["consultations"] = c_tbl["consultations"].astype(int)
                st.dataframe(
                    c_tbl,
                    hide_index=True,
                    column_config={
                        "citizen_id": st.column_config.NumberColumn("ID", format="%d"),
                        "name": st.column_config.TextColumn("Citizen", pinned=True),
                        "engagement_score": st.column_config.ProgressColumn(
                            "Engagement score",
                            min_value=0.0,
                            max_value=100.0,
                            format="%.1f",
                        ),
                        "consultations": st.column_config.NumberColumn(
                            "Consultations attended", format="%d"
                        ),
                    },
                    alt="Top 20 most engaged citizens with engagement score and consultations "
                    "attended.",
                )
            else:
                st.info("No citizen records available.")

# === Tab 5: Vehicles (Q5) ===
if vehicles_tab.open:
    with vehicles_tab:
        positions_df = run_query(
            """
            SELECT DISTINCT ON (vp.license_plate)
                   vp.license_plate, v.vehicle_type, v.energy, vp.ts, vp.latitude, vp.longitude
            FROM vehicle_position vp
            JOIN vehicle v USING (license_plate)
            ORDER BY vp.license_plate, vp.ts DESC
            """
        )
        energy_df = run_query(
            """
            SELECT v.energy,
                   count(*)::int AS trips,
                   round(sum(t.co2_saved_kg), 2)::float AS co2_saved_kg
            FROM trip t
            JOIN vehicle v USING (license_plate)
            JOIN district o ON o.district_id = t.origin_id
            JOIN district d ON d.district_id = t.destination_id
            WHERE o.name = ANY(%s) OR d.name = ANY(%s)
            GROUP BY v.energy
            ORDER BY co2_saved_kg DESC
            """,
            (active_districts, active_districts),
        )
        top_trips_df = run_query(
            """
            SELECT * FROM q5_top_trips
            WHERE origin = ANY(%s) OR destination = ANY(%s)
            LIMIT 20
            """,
            (active_districts, active_districts),
        )

        fleet_col, energy_col = st.columns(2)
        with fleet_col.card(
            "Last known fleet positions",
            icon=":material/my_location:",
            caption=f"All {len(positions_df)} vehicles (not district-filtered)",
            help="Most recent GPS position reported by each autonomous vehicle. Basemap tiles "
            "require an internet connection.",
        ) as card:
            sql_popover(card.header_extras, SQL_VEHICLE_POSITIONS, "Query behind fleet map")
            if len(positions_df):
                pos_plot = positions_df.copy()
                pos_plot["Vehicle type"] = pos_plot["vehicle_type"].map(
                    lambda t: VEHICLE_TYPE_LABELS.get(t, t)
                )
                pos_plot["Energy"] = pos_plot["energy"].map(lambda e: ENERGY_LABELS.get(e, e))
                pos_plot["Last ping"] = pos_plot["ts"].map(format_tunis_ts)
                fig_fleet = px.scatter_map(
                    pos_plot,
                    lat="latitude",
                    lon="longitude",
                    color="Vehicle type",
                    color_discrete_map=VEHICLE_COLORS,
                    category_orders={"Vehicle type": ["Shuttle", "Sweeper", "Waste truck"]},
                    hover_name="license_plate",
                    hover_data={
                        "Vehicle type": True,
                        "Energy": True,
                        "Last ping": True,
                        "latitude": False,
                        "longitude": False,
                    },
                    center=MAP_CENTER,
                    zoom=MAP_ZOOM,
                    map_style=MAP_STYLE,
                )
                fig_fleet.update_traces(marker={"size": 13, "opacity": 0.92})
                fig_fleet.update_layout(
                    margin={"l": 0, "r": 0, "t": 0, "b": 0},
                    legend={
                        "orientation": "h",
                        "yanchor": "top",
                        "y": 0.98,
                        "xanchor": "left",
                        "x": 0.02,
                        "title": {"text": ""},
                        "bgcolor": "rgba(255, 255, 255, 0.9)",
                    },
                )
                st.plotly_chart(
                    fig_fleet,
                    height=340,
                    config={"displayModeBar": False},
                    alt=(
                        f"Scatter map showing last known positions of {len(pos_plot)} autonomous "
                        "vehicles across Sousse colored by vehicle type."
                    ),
                )
                st.caption("Basemap tiles load from Carto Positron (offline shows blank backdrop).")
            else:
                st.info("No vehicle position records available.")

        energy_caption = (
            "Filtered trips (origin or destination matches selected districts)"
            if is_filtered
            else "All corridors — total CO₂ saved by propulsion energy"
        )
        with energy_col.card(
            "CO₂ saved by energy type",
            icon=":material/eco:",
            caption=energy_caption,
            help="Sum of trip.co2_saved_kg grouped by vehicle.energy.",
        ) as card:
            sql_popover(card.header_extras, SQL_ENERGY_SAVINGS, "Query behind energy savings")
            if len(energy_df):
                en_plot = energy_df.copy()
                en_plot["energy_label"] = en_plot["energy"].map(lambda e: ENERGY_LABELS.get(e, e))
                en_spec = {
                    "dataset": {"source": en_plot[["energy_label", "co2_saved_kg", "trips"]]},
                    "tooltip": {
                        "trigger": "axis",
                        "axisPointer": {"type": "shadow"},
                        "formatter": "{@energy_label}: {@co2_saved_kg} kg ({@trips} trips)",
                    },
                    "grid": build_base_echarts_grid(left=8, right=16, top=28, bottom=12),
                    "xAxis": {"type": "category", "axisTick": {"show": False}},
                    "yAxis": {"type": "value", "axisLabel": {"formatter": "%,.0f kg"}},
                    "series": [
                        {
                            "name": "CO₂ saved (kg)",
                            "type": "bar",
                            "barMaxWidth": 56,
                            "itemStyle": {"color": BRAND_PRIMARY},
                            "label": {
                                "show": True,
                                "position": "top",
                                "formatter": "%.1f kg",
                            },
                            "encode": {"x": "energy_label", "y": "co2_saved_kg"},
                        }
                    ],
                }
                st.echarts_chart(
                    en_spec,
                    height=340,
                    alt=(
                        "Bar chart comparing total CO₂ saved in kilograms across electric, "
                        "hybrid, and hydrogen autonomous vehicles."
                    ),
                )
                st.caption(
                    "Based on published emission factors (UK 2026, Ember, IEA) and OSRM routes."
                )
            else:
                st.info("No trips match the current district filter.")

        trips_caption = (
            "Top 20 trips where origin or destination matches the selected districts"
            if is_filtered
            else "Top 20 trips across all corridors ranked by CO₂ saved"
        )
        with st.card(
            "Top CO₂-saving trips (top 20)",
            icon=":material/route:",
            caption=trips_caption,
            help="View q5_top_trips ordered by co2_saved_kg descending.",
        ) as card:
            sql_popover(card.header_extras, SQL_Q5_TRIPS, "View: q5_top_trips")
            if len(top_trips_df):
                t_tbl = top_trips_df.copy()
                t_tbl["vehicle_type"] = t_tbl["vehicle_type"].map(
                    lambda v: VEHICLE_TYPE_LABELS.get(v, v)
                )
                t_tbl["energy"] = t_tbl["energy"].map(lambda e: ENERGY_LABELS.get(e, e))
                t_tbl["corridor"] = t_tbl.apply(
                    lambda r: f"{r['origin']} to {r['destination']}", axis=1
                )
                t_tbl["duration_min"] = t_tbl["duration_min"].astype(int)
                t_tbl["co2_saved_kg"] = t_tbl["co2_saved_kg"].astype(float)
                display_trips = t_tbl[
                    [
                        "license_plate",
                        "vehicle_type",
                        "energy",
                        "corridor",
                        "started_at",
                        "duration_min",
                        "co2_saved_kg",
                    ]
                ]
                st.dataframe(
                    display_trips,
                    hide_index=True,
                    column_config={
                        "license_plate": st.column_config.TextColumn("Plate", pinned=True),
                        "vehicle_type": st.column_config.TextColumn("Vehicle type"),
                        "energy": st.column_config.TextColumn("Energy"),
                        "corridor": st.column_config.TextColumn("Corridor"),
                        "started_at": st.column_config.DatetimeColumn(
                            "Started (Tunis)",
                            format="D MMM YYYY, HH:mm",
                            timezone=TUNIS_TZ,
                        ),
                        "duration_min": st.column_config.NumberColumn(
                            "Duration", format="%d min"
                        ),
                        "co2_saved_kg": st.column_config.NumberColumn(
                            "CO₂ saved", format="%.3f kg"
                        ),
                    },
                    alt=(
                        "Top 20 autonomous vehicle trips ranked by kilograms of CO₂ saved, "
                        "showing plate, type, energy, corridor, start time, and duration."
                    ),
                )
            else:
                st.info("No trips match the current district filter.")

# ---------------------------------------------------------------------------
# Collapsed bottom expander: data quality and daily report
# ---------------------------------------------------------------------------

dq_expander = st.expander(
    "Data quality and daily report",
    icon=":material/fact_check:",
    expanded=False,
    key="data_quality_expander",
    on_change="rerun",
)
if dq_expander.open:
    with dq_expander:
        counts_col, rejects_col, report_col = st.columns([1.2, 1.3, 1.2])

        with counts_col.card(
            "Table row counts",
            icon=":material/table_rows:",
            caption="All 15 PostgreSQL tables",
        ):
            union_sql = " UNION ALL ".join(
                f"SELECT '{tbl}' AS table_name, count(*)::int AS row_count FROM {tbl}"
                for tbl in ALL_TABLES
            )
            counts_df = run_query(f"{union_sql} ORDER BY table_name")
            st.dataframe(
                counts_df,
                hide_index=True,
                height=320,
                column_config={
                    "table_name": st.column_config.TextColumn("Table", pinned=True),
                    "row_count": st.column_config.NumberColumn("Rows", format="%,d"),
                },
                alt="Row counts across all 15 PostgreSQL tables in Neo-Sousse 2030.",
            )

        with rejects_col.card(
            "ETL rejected rows",
            icon=":material/filter_alt_off:",
            caption="Audit log from data/rejects.csv",
        ):
            rejects_path = Path("data/rejects.csv")
            if rejects_path.exists():
                rejects_df = pd.read_csv(rejects_path)
                if len(rejects_df) and {"table", "reason"}.issubset(rejects_df.columns):
                    rj_summary = (
                        rejects_df.groupby(["table", "reason"])
                        .size()
                        .reset_index(name="rejected_rows")
                        .sort_values("rejected_rows", ascending=False)
                    )
                    st.caption(f"{len(rejects_df):,} dirty rows rejected during the last ETL run.")
                    st.dataframe(
                        rj_summary,
                        hide_index=True,
                        height="auto",
                        column_config={
                            "table": st.column_config.TextColumn("Table"),
                            "reason": st.column_config.TextColumn("Reason"),
                            "rejected_rows": st.column_config.NumberColumn("Count", format="%,d"),
                        },
                        alt="Summary of dirty rows rejected by the ETL pipeline grouped by table "
                        "and reason.",
                    )
                else:
                    st.caption("data/rejects.csv contains no rejected rows.")
            else:
                st.caption(
                    "No data/rejects.csv found. Run `uv run python -m src.etl` to create it."
                )

        with report_col.card(
            "Latest daily air report",
            icon=":material/description:",
            caption="Output of src.daily_report",
        ):
            reports_dir = Path("data/reports")
            reports = sorted(reports_dir.glob("air_quality_*.md")) if reports_dir.exists() else []
            if reports:
                latest_report = reports[-1]
                report_bytes = latest_report.read_bytes()
                report_text = report_bytes.decode("utf-8", errors="replace")
                st.caption(f"File: `{latest_report.name}`")
                st.download_button(
                    "Download report",
                    data=report_bytes,
                    file_name=latest_report.name,
                    mime="text/markdown",
                    icon=":material/download:",
                    width="stretch",
                )
                st.code(report_text, language=None, wrap_lines=True)
            else:
                st.caption(
                    "No report found yet. Run `uv run python -m src.daily_report` to generate "
                    "the latest air quality report."
                )
