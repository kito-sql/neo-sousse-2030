"""Task 10: Neo-Sousse 2030 interactive smart city dashboard.

Usage: uv run streamlit run dashboard.py
"""

from __future__ import annotations

import math
import time
from pathlib import Path
from typing import Any

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.db import query

st.set_page_config(
    page_title="Neo-Sousse 2030",
    page_icon=":material/location_city:",
    layout="wide",
)

# ---------------------------------------------------------------------------
# Language: every visible text is written once in English and once in French
# ---------------------------------------------------------------------------

LANGUAGES = {"en": "English", "fr": "Français"}
if "lang" not in st.session_state:  # first visit: read the address, for example ?lang=fr
    asked = st.query_params.get("lang")
    st.session_state.lang = asked if asked in LANGUAGES else "en"
LANG = st.session_state.lang

MONTHS_FR = [
    "janvier",
    "février",
    "mars",
    "avril",
    "mai",
    "juin",
    "juillet",
    "août",
    "septembre",
    "octobre",
    "novembre",
    "décembre",
]


def t(english: str, french: str) -> str:
    return french if LANG == "fr" else english


def num(value: float, decimals: int = 0, sign: bool = False) -> str:
    """1,234.5 in English, 1 234,5 in French."""
    text = f"{value:{'+' if sign else ''},.{decimals}f}"
    return text.replace(",", "\u00a0").replace(".", ",") if LANG == "fr" else text


def pct(value: float, decimals: int = 0) -> str:
    return num(value, decimals) + t("%", "\u00a0%")


def month_name(value: Any) -> str:
    month = pd.Timestamp(value)
    return t(month.strftime("%B %Y"), f"{MONTHS_FR[month.month - 1]} {month.year}")


# ---------------------------------------------------------------------------
# Constants and visual tokens (aligned with .streamlit/config.toml)
# ---------------------------------------------------------------------------

WHO_PM25_LIMIT = 15.0
AVAILABILITY_TARGET_PCT = 90.0
TUNIS_TZ = "Africa/Tunis"
ANOMALY_LIMIT = 50
REPLAY_HOURS = 168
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
    t("Shuttle", "Navette"): "#164E63",
    t("Sweeper", "Balayeuse"): "#0F766E",
    t("Waste truck", "Camion-benne"): "#B45309",
}

SENSOR_TYPE_LABELS = {
    "air_quality": t("Air quality", "Qualité de l'air"),
    "traffic": t("Traffic", "Trafic"),
    "energy": t("Energy", "Énergie"),
    "waste": t("Waste", "Déchets"),
    "lighting": t("Lighting", "Éclairage"),
}
ACTIVE = t("Active", "Actif")
IN_MAINTENANCE = t("In maintenance", "En maintenance")
OUT_OF_SERVICE = t("Out of service", "Hors service")
SENSOR_STATUS_LABELS = {
    "active": ACTIVE,
    "maintenance": IN_MAINTENANCE,
    "out_of_service": OUT_OF_SERVICE,
}
CURATIVE = "Curative"
CORRECTIVE = "Corrective"
PREDICTIVE = t("Predictive", "Prédictive")
APPROVED = t("Approved predictive", "Prédictives approuvées")
NATURE_LABELS = {
    "curative": CURATIVE,
    "corrective": CORRECTIVE,
    "predictive": PREDICTIVE,
}
VEHICLE_TYPE_LABELS = {
    "shuttle": t("Shuttle", "Navette"),
    "sweeper": t("Sweeper", "Balayeuse"),
    "waste_truck": t("Waste truck", "Camion-benne"),
}
ENERGY_LABELS = {
    "electric": t("Electric", "Électrique"),
    "hybrid": t("Hybrid", "Hybride"),
    "hydrogen": t("Hydrogen", "Hydrogène"),
}
MOBILITY_LABELS = {
    "car": t("Car", "Voiture"),
    "public_transport": t("Public transport", "Transport en commun"),
    "carpooling": t("Carpooling", "Covoiturage"),
    "cycling": t("Cycling", "Vélo"),
    "walking": t("Walking", "Marche"),
}
UNIT_LABELS = {
    "ug/m3": "µg/m³",
    "veh/h": t("vehicles / hour", "véhicules / heure"),
}
REJECT_LABELS = {
    "duplicate": t("Duplicate row", "Ligne en double"),
    "missing value": t("Missing value", "Valeur manquante"),
    "negative value": t("Negative value", "Valeur négative"),
    "unknown sensor": t("Unknown sensor", "Capteur inconnu"),
    "needs a performer and a validator": t(
        "Needs a performer and a validator", "Il faut un exécutant et un validateur"
    ),
}

# Table name in the database -> what it contains
ALL_TABLES = {
    "district": t("Districts", "Arrondissements"),
    "owner": t("Sensor owners", "Propriétaires des capteurs"),
    "sensor_type": t("Sensor types", "Types de capteurs"),
    "sensor": t("Sensors", "Capteurs"),
    "sensor_reading": t("Sensor readings", "Mesures des capteurs"),
    "technician": t("Technicians", "Techniciens"),
    "intervention": t("Interventions", "Interventions"),
    "intervention_technician": t("Technicians per intervention", "Techniciens par intervention"),
    "citizen": t("Citizens", "Citoyens"),
    "citizen_mobility": t("Transport used by citizens", "Transports des citoyens"),
    "consultation": t("Public consultations", "Consultations publiques"),
    "participation": t("Participation in consultations", "Participations aux consultations"),
    "vehicle": t("Vehicles", "Véhicules"),
    "vehicle_position": t("Vehicle positions", "Positions des véhicules"),
    "trip": t("Trips", "Trajets"),
}

# Every short form that can appear on the page, with its meaning
ABBREVIATIONS = {
    "PM2.5": t(
        "Fine particles in the air, smaller than 2.5 micrometres",
        "Particules fines dans l'air, de moins de 2,5 micromètres",
    ),
    "µg/m³": t("Microgram per cubic metre of air", "Microgramme par mètre cube d'air"),
    "CO₂": t("Carbon dioxide", "Dioxyde de carbone"),
    "kg": t("Kilogram", "Kilogramme"),
    "kWh": t("Kilowatt-hour, a quantity of energy", "Kilowattheure, une quantité d'énergie"),
    "lux": t("Unit of light level", "Unité de niveau de lumière"),
    "SQL": t(
        "Structured Query Language, used to question the database",
        "Structured Query Language, langage pour interroger la base de données",
    ),
    "CAMS": t(
        "Copernicus Atmosphere Monitoring Service, the European air quality model",
        "Copernicus Atmosphere Monitoring Service, le modèle européen de qualité de l'air",
    ),
    "OSRM": t(
        "Open Source Routing Machine, a road route calculator",
        "Open Source Routing Machine, un calculateur d'itinéraires routiers",
    ),
    "CC BY 4.0": t(
        "Creative Commons Attribution licence, version 4.0: free use if the source is named",
        "Licence Creative Commons Attribution, version 4.0 : usage libre si la source est citée",
    ),
}

# Visible under the header: there are no physical sensors, so every source is named.
LINK_OPEN_METEO = "[Open-Meteo](https://open-meteo.com/)"
LINK_OSM = "© [OpenStreetMap](https://www.openstreetmap.org/copyright)"
LINK_OSRM = "[Open Source Routing Machine](https://project-osrm.org)"
LINK_EMBER = (
    "[Ember / Our World in Data](https://ourworldindata.org/grapher/carbon-intensity-electricity)"
)
URL_UK = (
    "https://www.gov.uk/government/publications/greenhouse-gas-reporting-conversion-factors-2026"
)
URL_IEA = "https://www.iea.org/reports/global-hydrogen-review-2024"
LINK_TOYOTA = (
    "[Toyota]"
    "(https://media.toyota.co.uk/wp-content/uploads/sites/5/pdf/230123M-Mirai-Tech-Spec.pdf)"
)
DATA_SOURCES = t(
    "No physical sensors: real data comes from public sources, the rest is simulated. "
    f"**Air:** Copernicus atmosphere model through {LINK_OPEN_METEO}, licence CC BY 4.0. "
    f"**Districts and routes:** {LINK_OSM} contributors, {LINK_OSRM}. "
    f"**Carbon dioxide (CO₂) factors:** {LINK_EMBER}, [United Kingdom government]({URL_UK}), "
    f"[International Energy Agency]({URL_IEA}), {LINK_TOYOTA}. "
    "**Simulated:** other sensors, maintenance, citizens, vehicles.",
    "Aucun capteur physique : les données réelles viennent de sources publiques, "
    "le reste est simulé. "
    f"**Air :** modèle atmosphérique Copernicus via {LINK_OPEN_METEO}, licence CC BY 4.0. "
    f"**Arrondissements et routes :** contributeurs {LINK_OSM}, {LINK_OSRM}. "
    f"**Facteurs de dioxyde de carbone (CO₂) :** {LINK_EMBER}, "
    f"[gouvernement du Royaume-Uni]({URL_UK}), "
    f"[Agence internationale de l'énergie]({URL_IEA}), {LINK_TOYOTA}. "
    "**Simulé :** autres capteurs, maintenance, citoyens, véhicules.",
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

SQL_REPLAY = """SELECT r.ts, d.name AS district, s.type_code, ty.unit, r.value
FROM sensor_reading r
JOIN sensor s USING (sensor_id)
JOIN sensor_type ty USING (type_code)
JOIN district d USING (district_id)
WHERE r.ts BETWEEN %s AND %s
ORDER BY r.ts;"""

SQL_REPLAY_ABNORMAL = """SELECT ts, district, type_code, unit, value
FROM a2_sensor_anomalies
WHERE ts BETWEEN %s AND %s;"""

SQL_REPLAY_BOUNDS = """SELECT min(ts)::date + 1 AS first_day,
       max(ts)::date AS last_day,
       (SELECT r.ts::date FROM sensor_reading r JOIN sensor s USING (sensor_id)
        WHERE s.type_code = 'air_quality' ORDER BY r.value DESC LIMIT 1) AS worst_day
FROM sensor_reading;"""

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


TABS = [
    (":material/air: Air quality", ":material/air: Qualité de l'air"),
    (":material/sensors: Sensors", ":material/sensors: Capteurs"),
    (":material/build: Maintenance", ":material/build: Maintenance"),
    (":material/groups: Citizens", ":material/groups: Citoyens"),
    (":material/directions_bus: Vehicles", ":material/directions_bus: Véhicules"),
    (":material/play_circle: Live replay", ":material/play_circle: Rejeu en direct"),
]


def change_language() -> None:
    """Tab names change with the language, so reopen the same tab under its new name."""
    st.query_params["lang"] = st.session_state.lang
    current = st.session_state.get("active_tab")
    for names in TABS:
        if current in names:
            st.session_state.active_tab = names[st.session_state.lang == "fr"]
            return


def refresh_data() -> None:
    st.cache_data.clear()
    st.toast(t("Data reloaded.", "Données rechargées."), icon=":material/refresh:")


def format_tunis_ts(ts: Any) -> str:
    if pd.isna(ts):
        return t("Unavailable", "Indisponible")
    parsed = pd.Timestamp(ts)
    if parsed.tzinfo is None:
        parsed = parsed.tz_localize(TUNIS_TZ)
    else:
        parsed = parsed.tz_convert(TUNIS_TZ)
    return f"{parsed.day} {month_name(parsed)}, {parsed:%H:%M}"


def sql_popover(header_extras: Any, sql_text: str, view: str | None = None) -> None:
    label = t("Query", "Requête")
    with header_extras.popover(label, icon=":material/data_object:", type="tertiary"):
        st.caption(
            t(f"Database view: {view}", f"Vue de la base de données : {view}")
            if view
            else t("Database query of this panel", "Requête de ce panneau")
        )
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
        t(
            "Run `uv run python -m src.etl` to load the Neo-Sousse data.",
            "Lancez `uv run python -m src.etl` pour charger les données de Neo-Sousse.",
        ),
        title=t("The database is empty", "La base de données est vide"),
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
popover_label = t("Filters", "Filtres") + (f" ({active_count})" if active_count else "")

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
        st.segmented_control(
            t("Language", "Langue"),
            list(LANGUAGES),
            required=True,
            format_func=LANGUAGES.get,
            key="lang",
            on_change=change_language,
            label_visibility="collapsed",
        )
        with st.popover(
            t("Abbreviations", "Abréviations"),
            icon=":material/menu_book:",
            key="abbreviations_popover",
        ):
            st.table(ABBREVIATIONS, border="horizontal")
        with st.popover(
            popover_label,
            icon=":material/tune:",
            size="medium",
            key="filters_popover",
        ):
            selected_raw = st.pills(
                t("Districts", "Arrondissements"),
                all_districts,
                selection_mode="multi",
                key="districts",
                bind="query-params",
                help=t(
                    "Leave empty to include all six districts.",
                    "Laissez vide pour inclure les six arrondissements.",
                ),
            )
            with st.container(horizontal=True, gap="small"):
                st.button(
                    t("Reset filters", "Réinitialiser les filtres"),
                    icon=":material/restart_alt:",
                    on_click=reset_filters,
                )
                st.button(
                    t("Reload data", "Recharger les données"),
                    icon=":material/refresh:",
                    on_click=refresh_data,
                )

valid_selected = [d for d in (selected_raw or []) if d in all_districts]
is_filtered = bool(valid_selected) and len(valid_selected) < len(all_districts)
active_districts = valid_selected if valid_selected else all_districts

if is_filtered:
    joined_names = ", ".join(active_districts)
    counts = f"{len(active_districts)} / {len(all_districts)}"
    filter_summary = t(
        f"Showing {counts} districts: {joined_names}.",
        f"{counts} arrondissements affichés : {joined_names}.",
    )
else:
    filter_summary = t(
        f"Showing all {len(all_districts)} districts.",
        f"Les {len(all_districts)} arrondissements sont affichés.",
    )

summary_slot.caption(
    t(
        f"Latest reading: {snapshot_label} (Tunis time). ",
        f"Dernière mesure : {snapshot_label} (heure de Tunis). ",
    )
    + filter_summary
)
st.caption(DATA_SOURCES)

# ---------------------------------------------------------------------------
# Key figures (shared across tabs)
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

fine_particles = t("Fine particles (PM2.5), last 24 hours", "Particules fines (PM2.5), 24 heures")
whole_city = t("Whole city", "Toute la ville")
no_data = t("No data", "Aucune donnée")

with st.grid(4, min_column_width=190, gap="medium"):
    # Key figure 1: Mean PM2.5 (last 24 h)
    if len(zones_df):
        pm25_mean = float(zones_df["avg_pm25"].astype(float).mean())
        pm25_delta = pm25_mean - WHO_PM25_LIMIT
        spark_data = pm25_daily_df["avg_pm25"].astype(float).tolist() or None
        st.metric(
            fine_particles,
            f"{num(pm25_mean, 1)} µg/m³",
            f"{num(pm25_delta, 1, sign=True)} µg/m³",
            delta_color="inverse",
            delta_description=t("against the limit of 15", "par rapport à la limite de 15"),
            chart_data=spark_data,
            chart_type="line",
            icon=":material/air:",
            border=True,
            height="stretch",
            help=t(
                "Average of the selected districts over the latest 24 hours, compared with the "
                "World Health Organization limit. The line shows the daily mean over 7 days.",
                "Moyenne des arrondissements choisis sur les dernières 24 heures, comparée à la "
                "limite de l'Organisation mondiale de la santé. La courbe montre la moyenne "
                "de chaque jour sur 7 jours.",
            ),
        )
    else:
        st.metric(
            fine_particles,
            no_data,
            None,
            delta_color="off",
            delta_arrow="off",
            delta_description=t("against the limit of 15", "par rapport à la limite de 15"),
            icon=":material/air:",
            border=True,
            height="stretch",
        )

    # Key figure 2: Sensors available (%)
    total_sensors = int(availability_df["sensors"].sum()) if len(availability_df) else 0
    active_sensors = int(availability_df["active"].sum()) if len(availability_df) else 0
    if total_sensors:
        avail_pct = 100.0 * active_sensors / total_sensors
        st.metric(
            t("Sensors available", "Capteurs disponibles"),
            pct(avail_pct),
            num(avail_pct - AVAILABILITY_TARGET_PCT, 1, sign=True) + " points",
            delta_color="normal",
            delta_description=t(
                f"{active_sensors} / {total_sensors} active, target 90%",
                f"{active_sensors} / {total_sensors} actifs, objectif 90 %",
            ),
            icon=":material/sensors:",
            border=True,
            height="stretch",
            help=t(
                "Share of installed sensors that are active in the selected districts, "
                "compared with a target of 90%.",
                "Part des capteurs installés qui sont actifs dans les arrondissements choisis, "
                "comparée à un objectif de 90 %.",
            ),
        )
    else:
        st.metric(
            t("Sensors available", "Capteurs disponibles"),
            no_data,
            None,
            delta_color="off",
            delta_arrow="off",
            delta_description=t("target 90%", "objectif 90 %"),
            icon=":material/sensors:",
            border=True,
            height="stretch",
        )

    # Key figure 3: Predictive savings (whole city, latest month)
    if len(savings_df):
        sav_month = month_name(savings_df["month"].iloc[0])
        sav_val = float(savings_df["savings_tnd"].iloc[0] or 0.0)
        sav_approved = int(savings_df["approved"].iloc[0] or 0)
        sav_total = int(savings_df["interventions"].iloc[0] or 0)
        st.metric(
            t(f"Predictive savings, {sav_month}", f"Économies prédictives, {sav_month}"),
            num(sav_val) + " dinars",
            t(
                f"{sav_approved} / {sav_total} approved",
                f"{sav_approved} / {sav_total} approuvées",
            ),
            delta_color="off",
            delta_arrow="off",
            delta_description=whole_city,
            icon=":material/savings:",
            border=True,
            height="stretch",
            help=t(
                "Estimated savings, in Tunisian dinars, from predictive interventions approved "
                "by the artificial intelligence: mean curative cost for the same sensor type "
                "minus actual cost. The district filter does not apply.",
                "Économies estimées, en dinars tunisiens, des interventions prédictives "
                "approuvées par l'intelligence artificielle : coût curatif moyen pour le même "
                "type de capteur, moins le coût réel. Le filtre ne s'applique pas.",
            ),
        )
    else:
        st.metric(
            t("Predictive savings", "Économies prédictives"),
            no_data,
            None,
            delta_color="off",
            delta_arrow="off",
            delta_description=whole_city,
            icon=":material/savings:",
            border=True,
            height="stretch",
        )

    # Key figure 4: CO2 saved by trips
    trip_count = int(trips_summary_df["trips"].iloc[0]) if len(trips_summary_df) else 0
    co2_total = float(trips_summary_df["co2_saved_kg"].iloc[0]) if len(trips_summary_df) else 0.0
    st.metric(
        t("Carbon dioxide (CO₂) saved by trips", "Dioxyde de carbone (CO₂) évité"),
        num(co2_total) + " kg",
        num(trip_count) + t(" trips", " trajets"),
        delta_color="off",
        delta_arrow="off",
        delta_description=t("from or to these districts", "depuis ou vers ces arrondissements")
        if is_filtered
        else whole_city,
        icon=":material/eco:",
        border=True,
        height="stretch",
        help=t(
            "Estimated total for autonomous vehicle trips, compared with a petrol car. With a "
            "filter, a trip counts if it starts or ends in a selected district.",
            "Total estimé pour les trajets des véhicules autonomes, par rapport à une voiture "
            "à essence. Avec un filtre, un trajet compte s'il part d'un arrondissement choisi "
            "ou s'il y arrive.",
        ),
    )

# ---------------------------------------------------------------------------
# Six lazy-loaded tabs
# ---------------------------------------------------------------------------

air_tab, sensors_tab, maint_tab, citizens_tab, vehicles_tab, live_tab = st.tabs(
    [t(*names) for names in TABS],
    key="active_tab",
    on_change="rerun",
)

# === Tab 1: Air quality (Q1, A1) ===
if air_tab.open:
    with air_tab:
        with st.container(horizontal=True, vertical_alignment="center", gap="medium"):
            days = st.segmented_control(
                t("Pollution history", "Historique de pollution"),
                [7, 14, 30, 60],
                default=7,
                required=True,
                format_func=lambda d: t(f"{d} days", f"{d} jours"),
                key="aq_days",
                bind="query-params",
                label_visibility="collapsed",
            )
            st.caption(
                t(
                    "This period applies to the map and to the hourly chart. The zones table "
                    "covers the last 24 hours, and the traffic chart uses all the data.",
                    "Cette période s'applique à la carte et au graphique par heure. Le tableau "
                    "des zones porte sur 24 heures, et le graphique du trafic sur toutes les "
                    "données.",
                )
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
        scale_text = t(
            f"same scale for the whole city: 0 to {global_sensor_max:.0f} µg/m³",
            f"même échelle pour toute la ville : 0 à {global_sensor_max:.0f} µg/m³",
        )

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
            t("Fine particles (PM2.5) by district", "Particules fines (PM2.5) par arrondissement"),
            icon=":material/map:",
            caption=t(f"Last {days} days, ", f"{days} derniers jours, ") + scale_text,
            help=t(
                "The colours do not change with the filter, so a clean district never looks "
                "polluted. Values come from the Copernicus model, in squares of about 11 "
                "kilometres, so neighbouring districts can share a value. The map needs internet.",
                "Les couleurs ne changent pas avec le filtre : un arrondissement propre ne "
                "paraît donc jamais pollué. Les valeurs viennent du modèle Copernicus, par carrés "
                "d'environ 11 kilomètres : des arrondissements voisins peuvent avoir la même "
                "valeur. La carte a besoin d'internet.",
            ),
        ) as card:
            sql_popover(card.header_extras, SQL_AIR_POINTS)
            if len(points_df):
                map_data = points_df.copy()
                map_data["pm25"] = map_data["pm25"].astype(float)
                map_data["vs_who"] = map_data["pm25"] - WHO_PM25_LIMIT
                map_hover = t(
                    "<b>%{customdata[0]}</b><br>Mean: %{customdata[1]:.1f} µg/m³<br>"
                    "Against the limit of 15: %{customdata[2]:+.1f} µg/m³<extra></extra>",
                    "<b>%{customdata[0]}</b><br>Moyenne : %{customdata[1]:.1f} µg/m³<br>"
                    "Par rapport à la limite de 15 : %{customdata[2]:+.1f} µg/m³<extra></extra>",
                )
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
                fig_map.update_traces(hovertemplate=map_hover)
                fig_map.add_trace(
                    go.Scattermap(
                        lat=map_data["latitude"],
                        lon=map_data["longitude"],
                        mode="markers",
                        marker={"size": 7, "color": "#14212B", "opacity": 0.65},
                        customdata=map_data[["district", "pm25", "vs_who"]].to_numpy(),
                        hovertemplate=map_hover,
                        showlegend=False,
                    )
                )
                fig_map.update_layout(
                    separators=t(".,", ", "),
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
                    alt=t(
                        f"Map of fine particles in Sousse over the last {days} days.",
                        f"Carte des particules fines à Sousse sur les {days} derniers jours.",
                    ),
                )
                st.caption(
                    t(
                        "Each dot is a virtual air sensor. Values under 10 µg/m³ are low, so "
                        "they stay very pale.",
                        "Chaque point est un capteur d'air virtuel. Les valeurs sous 10 µg/m³ "
                        "sont faibles et restent donc très pâles.",
                    )
                )
            else:
                st.info(
                    t(
                        "No air quality reading for this filter.",
                        "Aucune mesure de l'air pour ce filtre.",
                    )
                )

        with heat_col.card(
            t("Fine particles (PM2.5) by hour", "Particules fines (PM2.5) par heure"),
            icon=":material/schedule:",
            caption=t(
                f"Mean over the last {days} days, Tunis time",
                f"Moyenne sur les {days} derniers jours, heure de Tunis",
            ),
            help=t(
                "The colours follow the same scale as the map.",
                "Les couleurs suivent la même échelle que la carte.",
            ),
        ) as card:
            sql_popover(card.header_extras, SQL_AIR_HOURLY)
            if len(hourly_df):
                hm = hourly_df.copy()
                hm["pm25"] = hm["pm25"].astype(float)
                district_order = (
                    hm.groupby("district")["pm25"].mean().sort_values(ascending=True).index.tolist()
                )
                hours_order = [t(f"{h:02d}:00", f"{h} h") for h in range(24)]
                hm["value_label"] = hm["pm25"].map(lambda v: num(v, 1))
                hm["hour_label"] = hm["hour_num"].map(lambda h: hours_order[int(h)])

                hm_spec = {
                    "dataset": {"source": hm[["hour_label", "district", "pm25", "value_label"]]},
                    "tooltip": {
                        "position": "top",
                        "formatter": "{@district}, {@hour_label} : {@value_label} µg/m³",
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
                            "name": t("Mean", "Moyenne"),
                            "type": "heatmap",
                            "encode": {"x": "hour_label", "y": "district", "value": "pm25"},
                            "emphasis": {"itemStyle": {"borderColor": "#14212B", "borderWidth": 1}},
                        }
                    ],
                }

                st.echarts_chart(
                    hm_spec,
                    height=340,
                    alt=t(
                        "Mean fine particles for each district and hour of the day.",
                        "Moyenne des particules fines par arrondissement et par heure.",
                    ),
                )
                st.caption(
                    t(
                        "The darker the box, the more polluted the air.",
                        "Plus la case est foncée, plus l'air est pollué.",
                    )
                )
            else:
                st.info(
                    t(
                        "No air quality reading for this filter.",
                        "Aucune mesure de l'air pour ce filtre.",
                    )
                )

        zones_col, lag_col = st.columns(2)
        with zones_col.card(
            t("Most polluted zones, last 24 hours", "Zones les plus polluées, 24 heures"),
            icon=":material/priority_high:",
            caption=t(
                "Compared with the World Health Organization limit (15 µg/m³)",
                "Comparées à la limite de l'Organisation mondiale de la santé (15 µg/m³)",
            ),
            help=t(
                "Mean and highest value of fine particles (PM2.5) in each selected district.",
                "Moyenne et valeur maximale des particules fines (PM2.5) dans chaque "
                "arrondissement choisi.",
            ),
        ) as card:
            sql_popover(card.header_extras, SQL_Q1_ZONES, "q1_polluted_zones")
            if len(zones_df):
                z_tbl = zones_df.copy()
                z_tbl["avg_pm25"] = z_tbl["avg_pm25"].astype(float)
                z_tbl["max_pm25"] = z_tbl["max_pm25"].astype(float)
                z_tbl["vs_who"] = z_tbl["avg_pm25"] - WHO_PM25_LIMIT
                z_tbl["status"] = z_tbl["avg_pm25"].map(
                    lambda v: (
                        t("Above the limit", "Au-dessus de la limite")
                        if v > WHO_PM25_LIMIT
                        else t("Within the limit", "Sous la limite")
                    )
                )
                st.dataframe(
                    z_tbl.style.format(
                        {
                            "avg_pm25": lambda v: num(v, 1),
                            "max_pm25": lambda v: num(v, 1),
                            "vs_who": lambda v: num(v, 1, sign=True),
                        }
                    ),
                    hide_index=True,
                    height="auto",
                    column_config={
                        "district": st.column_config.TextColumn(
                            t("District", "Arrondissement"), pinned=True
                        ),
                        "avg_pm25": st.column_config.NumberColumn(
                            t("Mean (µg/m³)", "Moyenne (µg/m³)")
                        ),
                        "max_pm25": st.column_config.NumberColumn(
                            t("Highest (µg/m³)", "Maximum (µg/m³)")
                        ),
                        "vs_who": st.column_config.NumberColumn(
                            t("Difference from 15", "Écart avec 15")
                        ),
                        "status": st.column_config.TextColumn(t("Result", "Résultat")),
                    },
                    alt=t(
                        "Districts ranked by mean fine particles over the last 24 hours.",
                        "Arrondissements classés selon la moyenne des particules fines sur "
                        "24 heures.",
                    ),
                )
            else:
                st.info(
                    t(
                        "No air quality reading for the last 24 hours.",
                        "Aucune mesure de l'air sur les dernières 24 heures.",
                    )
                )

        with lag_col.card(
            t("Link between traffic and pollution", "Lien entre trafic et pollution"),
            icon=":material/timeline:",
            caption=t(
                "Whole city, real fine particles and simulated traffic",
                "Toute la ville, particules fines réelles et trafic simulé",
            ),
            help=t(
                "Correlation between the traffic and the pollution measured 0 to 4 hours later: "
                "1 is a perfect link, 0 is no link. The traffic is simulated, so this chart "
                "proves nothing about the causes.",
                "Corrélation entre le trafic et la pollution mesurée 0 à 4 heures plus tard : "
                "1 est un lien parfait, 0 est une absence de lien. Le trafic est simulé : ce "
                "graphique ne prouve donc rien sur les causes.",
            ),
        ) as card:
            sql_popover(card.header_extras, SQL_A1_LAG, "a1_traffic_pollution_lag")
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
                lag_plot["lag_label"] = lag_plot["lag_hours"].map(
                    lambda h: t(
                        f"{h} hour" if h == 1 else f"{h} hours", f"{h} heure" + "s" * (h > 1)
                    )
                )
                lag_plot["value_label"] = lag_plot["correlation"].map(lambda r: num(r, 3))
                lag_plot["Peak lag"] = lag_plot.apply(
                    lambda r: r["correlation"] if r["lag_hours"] == peak_lag else None, axis=1
                )
                lag_plot["Other lags"] = lag_plot.apply(
                    lambda r: r["correlation"] if r["lag_hours"] != peak_lag else None, axis=1
                )
                lag_spec = {
                    "dataset": {
                        "source": lag_plot[["lag_label", "value_label", "Peak lag", "Other lags"]]
                    },
                    "legend": {"top": 0, "left": 0, "icon": "roundRect", "itemWidth": 10},
                    "tooltip": {
                        "trigger": "axis",
                        "axisPointer": {"type": "shadow"},
                        "formatter": "{@lag_label} : {@value_label}",
                    },
                    "grid": build_base_echarts_grid(left=12, right=20, top=56, bottom=40),
                    "xAxis": {
                        "type": "category",
                        "axisTick": {"show": False},
                        "name": t("Delay after the traffic", "Délai après le trafic"),
                        "nameLocation": "middle",
                        "nameGap": 26,
                    },
                    "yAxis": {
                        "type": "value",
                        "min": y_min,
                        "max": y_max,
                        "axisLabel": {"show": False},  # each bar shows its value
                    },
                    "series": [
                        {
                            "name": t("Strongest link", "Lien le plus fort"),
                            "type": "bar",
                            "stack": "lag",
                            "barWidth": "48%",
                            "itemStyle": {"color": BRAND_PRIMARY},
                            "label": {
                                "show": True,
                                "position": "top",
                                "formatter": "{@value_label}",
                            },
                            "encode": {"x": "lag_label", "y": "Peak lag"},
                        },
                        {
                            "name": t("Other delays", "Autres délais"),
                            "type": "bar",
                            "stack": "lag",
                            "barWidth": "48%",
                            "itemStyle": {"color": MUTED_BAR},
                            "label": {
                                "show": True,
                                "position": "top",
                                "formatter": "{@value_label}",
                            },
                            "encode": {"x": "lag_label", "y": "Other lags"},
                        },
                    ],
                }
                st.echarts_chart(
                    lag_spec,
                    height=290,
                    alt=t(
                        f"The strongest correlation is {num(peak_val, 3)}, {peak_lag} hours after "
                        "the traffic.",
                        f"La corrélation la plus forte est de {num(peak_val, 3)}, {peak_lag} "
                        "heures après le trafic.",
                    ),
                )
                st.caption(
                    t(
                        "Correlation: 1 is a perfect link, 0 is no link. "
                        f"The vertical scale stops at {num(y_max, 1)}.",
                        "Corrélation : 1 est un lien parfait, 0 est une absence de lien. "
                        f"L'échelle verticale s'arrête à {num(y_max, 1)}.",
                    )
                )
            else:
                st.info(t("No correlation available.", "Aucune corrélation disponible."))

# === Tab 2: Sensors (Q2, A2) ===
if sensors_tab.open:
    with sensors_tab:
        avail_col, status_col = st.columns(2)
        with avail_col.card(
            t("Available sensors by district", "Capteurs disponibles par arrondissement"),
            icon=":material/analytics:",
            caption=t(
                "Share of installed sensors that are active, target 90%",
                "Part des capteurs installés qui sont actifs, objectif 90 %",
            ),
            help=t(
                "A sensor is available when its status is active.",
                "Un capteur est disponible quand son état est actif.",
            ),
        ) as card:
            sql_popover(card.header_extras, SQL_Q2_AVAIL, "q2_sensor_availability")
            if len(availability_df):
                av_plot = availability_df.copy()
                av_plot["availability_pct"] = av_plot["availability_pct"].astype(float)
                av_plot["value_label"] = av_plot["availability_pct"].map(lambda v: pct(v))
                av_plot["active"] = av_plot["active"].astype(int)
                av_plot["sensors"] = av_plot["sensors"].astype(int)
                av_plot = av_plot.sort_values(["availability_pct", "district"], ascending=True)
                av_height = max(260, 72 + 34 * len(av_plot))
                av_spec = {
                    "dataset": {
                        "source": av_plot[
                            ["district", "availability_pct", "active", "sensors", "value_label"]
                        ]
                    },
                    "tooltip": {
                        "trigger": "axis",
                        "axisPointer": {"type": "shadow"},
                        "formatter": ("{@district} : {@value_label} ({@active} / {@sensors})"),
                    },
                    "grid": build_base_echarts_grid(left=8, right=46, top=28, bottom=12),
                    "xAxis": {
                        "type": "value",
                        "min": 0,
                        "max": 100,
                        "axisLabel": {"formatter": t("%.0f%%", "%.0f %%")},
                    },
                    "yAxis": {
                        "type": "category",
                        "axisTick": {"show": False},
                    },
                    "series": [
                        {
                            "name": t("Available", "Disponibles"),
                            "type": "bar",
                            "barMaxWidth": 28,
                            "itemStyle": {"color": BRAND_PRIMARY},
                            "label": {
                                "show": True,
                                "position": "right",
                                "formatter": "{@value_label}",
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
                                    "formatter": t("Target 90%", "Objectif 90 %"),
                                    "position": "end",
                                },
                                "data": [{"xAxis": AVAILABILITY_TARGET_PCT}],
                            },
                            "encode": {"x": "availability_pct", "y": "district"},
                        }
                    ],
                }
                st.echarts_chart(
                    av_spec,
                    height=av_height,
                    alt=t(
                        "Share of active sensors in each district, with the 90% target.",
                        "Part des capteurs actifs par arrondissement, avec l'objectif de 90 %.",
                    ),
                )
            else:
                st.info(t("No sensor for this filter.", "Aucun capteur pour ce filtre."))

        with status_col.card(
            t("Status by sensor type", "État par type de capteur"),
            icon=":material/layers:",
            caption=t(
                "Number of sensors in the selected districts",
                "Nombre de capteurs dans les arrondissements choisis",
            ),
        ) as card:
            sql_popover(card.header_extras, SQL_SENSOR_STATUS)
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
                for col in (ACTIVE, IN_MAINTENANCE, OUT_OF_SERVICE):
                    if col not in st_wide.columns:
                        st_wide[col] = 0
                st_wide["_total"] = (
                    st_wide[ACTIVE] + st_wide[IN_MAINTENANCE] + st_wide[OUT_OF_SERVICE]
                )
                st_wide = st_wide.sort_values(["_total", "sensor_type"], ascending=True)
                st_plot = st_wide[["sensor_type", ACTIVE, IN_MAINTENANCE, OUT_OF_SERVICE]].copy()
                # Replace 0 with None so zero-count segments omit cluttered labels.
                for col in (ACTIVE, IN_MAINTENANCE, OUT_OF_SERVICE):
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
                            "name": ACTIVE,
                            "type": "bar",
                            "stack": "status",
                            "barMaxWidth": 28,
                            "itemStyle": {"color": SEMANTIC_GREEN},
                            "label": {"show": True, "position": "inside", "color": "#FFFFFF"},
                            "encode": {"x": ACTIVE, "y": "sensor_type"},
                        },
                        {
                            "name": IN_MAINTENANCE,
                            "type": "bar",
                            "stack": "status",
                            "barMaxWidth": 28,
                            "itemStyle": {"color": SEMANTIC_AMBER},
                            "label": {"show": True, "position": "inside", "color": "#FFFFFF"},
                            "encode": {"x": IN_MAINTENANCE, "y": "sensor_type"},
                        },
                        {
                            "name": OUT_OF_SERVICE,
                            "type": "bar",
                            "stack": "status",
                            "barMaxWidth": 28,
                            "itemStyle": {"color": SEMANTIC_RED},
                            "label": {"show": True, "position": "inside", "color": "#FFFFFF"},
                            "encode": {"x": OUT_OF_SERVICE, "y": "sensor_type"},
                        },
                    ],
                }
                st.echarts_chart(
                    st_spec,
                    height=st_height,
                    alt=t(
                        "Number of sensors by type and status.",
                        "Nombre de capteurs par type et par état.",
                    ),
                )
            else:
                st.info(t("No sensor for this filter.", "Aucun capteur pour ce filtre."))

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
            t("Abnormal readings", "Mesures anormales"),
            icon=":material/warning:",
            caption=t(
                f"The latest {len(anomalies_df)} of {total_anomalies} abnormal readings",
                f"Les {len(anomalies_df)} dernières mesures anormales sur {total_anomalies}",
            ),
            help=t(
                "A reading is abnormal when it is more than 3 standard deviations away from the "
                "usual value of the same sensor at the same hour. The standard deviation "
                "measures how much the values usually vary.",
                "Une mesure est anormale quand elle s'éloigne de plus de 3 écarts-types de la "
                "valeur habituelle du même capteur à la même heure. L'écart-type mesure la "
                "variation habituelle des valeurs.",
            ),
        ) as card:
            sql_popover(card.header_extras, SQL_A2_ANOMALIES, "a2_sensor_anomalies")
            if len(anomalies_df):
                anom_tbl = anomalies_df.copy()
                anom_tbl["z_score"] = anom_tbl["z_score"].astype(float)
                anom_tbl["value_num"] = anom_tbl["value"].astype(float)
                anom_tbl["sensor_type"] = anom_tbl["type_code"].map(
                    lambda c: SENSOR_TYPE_LABELS.get(c, c)
                )
                anom_tbl["sensor_short"] = anom_tbl["sensor_id"].astype(str).str[:8]
                anom_tbl["reading"] = anom_tbl.apply(
                    lambda r: f"{num(r['value_num'], 1)} {UNIT_LABELS.get(r['unit'], r['unit'])}",
                    axis=1,
                )
                anom_tbl["severity"] = (
                    anom_tbl["z_score"]
                    .abs()
                    .map(lambda z: t("Extreme", "Extrême") if z >= 5.0 else t("High", "Forte"))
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
                    display_anom.style.format({"z_score": lambda z: num(z, 1, sign=True)}),
                    hide_index=True,
                    column_config={
                        "ts": st.column_config.DatetimeColumn(
                            t("Date, Tunis time", "Date, heure de Tunis"),
                            format=t("D MMMM YYYY, HH:mm", "DD/MM/YYYY HH:mm"),
                            timezone=TUNIS_TZ,
                        ),
                        "district": st.column_config.TextColumn(t("District", "Arrondissement")),
                        "sensor_type": st.column_config.TextColumn(
                            t("Sensor type", "Type de capteur")
                        ),
                        "sensor_short": st.column_config.TextColumn(
                            t("Sensor number", "Numéro du capteur"),
                            help=t(
                                "First 8 characters of the sensor's unique number.",
                                "8 premiers caractères du numéro unique du capteur.",
                            ),
                        ),
                        "reading": st.column_config.TextColumn(
                            t("Reading", "Mesure"), width="medium"
                        ),
                        "z_score": st.column_config.NumberColumn(
                            t("Standard deviations", "Écarts-types")
                        ),
                        "severity": st.column_config.TextColumn(
                            t("Severity", "Gravité"),
                            help=t(
                                "High: 3 to 5 standard deviations. Extreme: 5 or more.",
                                "Forte : 3 à 5 écarts-types. Extrême : 5 ou plus.",
                            ),
                        ),
                    },
                    alt=t("Latest abnormal readings.", "Dernières mesures anormales."),
                )
            else:
                st.info(
                    t(
                        "No abnormal reading in the selected districts.",
                        "Aucune mesure anormale dans les arrondissements choisis.",
                    ),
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
            t("Mean cost by type", "Coût moyen par nature"),
            icon=":material/payments:",
            caption=t(
                "Selected districts, in Tunisian dinars",
                "Arrondissements choisis, en dinars tunisiens",
            ),
            help=t(
                "Curative: repair after a breakdown. Corrective: fix a fault. Predictive: act "
                "before the breakdown.",
                "Curative : réparer après une panne. Corrective : corriger un défaut. "
                "Prédictive : agir avant la panne.",
            ),
        ) as card:
            sql_popover(card.header_extras, SQL_MAINT_NATURE)
            if len(maint_nature_df):
                mn_plot = maint_nature_df.copy()
                mn_plot["nature_label"] = mn_plot["nature"].map(lambda n: NATURE_LABELS.get(n, n))
                mn_plot["value_label"] = mn_plot["mean_cost_tnd"].map(lambda v: num(v) + " dinars")
                mn_plot = mn_plot.sort_values("mean_cost_tnd", ascending=True)
                cost_spec = {
                    "dataset": {
                        "source": mn_plot[["nature_label", "mean_cost_tnd", "value_label"]]
                    },
                    "tooltip": {
                        "trigger": "axis",
                        "axisPointer": {"type": "shadow"},
                        "formatter": "{@nature_label} : {@value_label}",
                    },
                    "grid": build_base_echarts_grid(left=8, right=84, top=20, bottom=12),
                    "xAxis": {"type": "value", "axisLabel": {"formatter": t("%,.0f", "%.0f")}},
                    "yAxis": {"type": "category", "axisTick": {"show": False}},
                    "series": [
                        {
                            "name": t("Mean cost", "Coût moyen"),
                            "type": "bar",
                            "barMaxWidth": 34,
                            "itemStyle": {"color": BRAND_PRIMARY},
                            "label": {
                                "show": True,
                                "position": "right",
                                "formatter": "{@value_label}",
                            },
                            "encode": {"x": "mean_cost_tnd", "y": "nature_label"},
                        }
                    ],
                }
                st.echarts_chart(
                    cost_spec,
                    height=280,
                    alt=t(
                        "Mean cost of curative, corrective and predictive interventions.",
                        "Coût moyen des interventions curatives, correctives et prédictives.",
                    ),
                )
            else:
                st.info(
                    t("No intervention for this filter.", "Aucune intervention pour ce filtre.")
                )

        with trend_col.card(
            t("Interventions by month", "Interventions par mois"),
            icon=":material/bar_chart:",
            caption=t(
                "Selected districts, number of interventions",
                "Arrondissements choisis, nombre d'interventions",
            ),
            help=t(
                "The line shows the predictive interventions approved by the artificial "
                "intelligence.",
                "La courbe montre les interventions prédictives approuvées par l'intelligence "
                "artificielle.",
            ),
        ) as card:
            sql_popover(card.header_extras, SQL_MAINT_MONTHLY)
            if len(maint_monthly_df):
                mm = maint_monthly_df.copy()
                mm["month_dt"] = pd.to_datetime(mm["month"])
                month_index = sorted(mm["month_dt"].unique())
                month_labels = [month_name(m) for m in month_index]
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
                for col in (PREDICTIVE, CORRECTIVE, CURATIVE):
                    trend_df[col] = (
                        piv[col].astype(int).tolist() if col in piv.columns else [0] * len(piv)
                    )
                trend_df[APPROVED] = approved_pred.astype(int).tolist()

                trend_spec = {
                    "dataset": {"source": trend_df},
                    "legend": {"top": 0, "left": 0, "icon": "roundRect", "itemWidth": 10},
                    "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}},
                    "grid": build_base_echarts_grid(left=8, right=16, top=36, bottom=12),
                    "xAxis": {"type": "category", "axisTick": {"show": False}},
                    "yAxis": {"type": "value", "minInterval": 1},
                    "series": [
                        {
                            "name": PREDICTIVE,
                            "type": "bar",
                            "stack": "total",
                            "barMaxWidth": 36,
                            "itemStyle": {"color": BRAND_PRIMARY},
                            "encode": {"x": "month", "y": PREDICTIVE},
                        },
                        {
                            "name": CORRECTIVE,
                            "type": "bar",
                            "stack": "total",
                            "barMaxWidth": 36,
                            "itemStyle": {"color": SLATE_BAR},
                            "encode": {"x": "month", "y": CORRECTIVE},
                        },
                        {
                            "name": CURATIVE,
                            "type": "bar",
                            "stack": "total",
                            "barMaxWidth": 36,
                            "itemStyle": {"color": "#B45309"},
                            "encode": {"x": "month", "y": CURATIVE},
                        },
                        {
                            "name": APPROVED,
                            "type": "line",
                            "showSymbol": True,
                            "symbolSize": 7,
                            "lineStyle": {"width": 2, "color": SEMANTIC_GREEN},
                            "itemStyle": {"color": SEMANTIC_GREEN},
                            "encode": {"x": "month", "y": APPROVED},
                        },
                    ],
                }
                st.echarts_chart(
                    trend_spec,
                    height=280,
                    alt=t(
                        "Number of interventions by month and type.",
                        "Nombre d'interventions par mois et par nature.",
                    ),
                )
            else:
                st.info(
                    t("No intervention for this filter.", "Aucune intervention pour ce filtre.")
                )

        table_col, sav_col = st.columns([3, 2])
        with table_col.card(
            t("Interventions by type", "Interventions par nature"),
            icon=":material/table_chart:",
            caption=t(
                "Selected districts: duration, cost and carbon dioxide (CO₂) avoided",
                "Arrondissements choisis : durée, coût et dioxyde de carbone (CO₂) évité",
            ),
        ) as card:
            sql_popover(card.header_extras, SQL_MAINT_NATURE)
            if len(maint_nature_df):
                mn_tbl = maint_nature_df.copy()
                mn_tbl["nature"] = mn_tbl["nature"].map(lambda n: NATURE_LABELS.get(n, n))
                st.dataframe(
                    mn_tbl.style.format(
                        {
                            "mean_duration_min": lambda v: f"{num(v)} minutes",
                            "mean_cost_tnd": lambda v: f"{num(v, 2)} dinars",
                            "co2_reduction_kg": lambda v: f"{num(v, 1)} kg",
                        }
                    ),
                    hide_index=True,
                    height="auto",
                    column_config={
                        "nature": st.column_config.TextColumn(t("Type", "Nature"), pinned=True),
                        "interventions": st.column_config.NumberColumn(t("Number", "Nombre")),
                        "mean_duration_min": st.column_config.NumberColumn(
                            t("Mean duration", "Durée moyenne")
                        ),
                        "mean_cost_tnd": st.column_config.NumberColumn(
                            t("Mean cost", "Coût moyen")
                        ),
                        "co2_reduction_kg": st.column_config.NumberColumn(
                            t("CO₂ avoided", "CO₂ évité")
                        ),
                    },
                    alt=t("Interventions by type.", "Interventions par nature."),
                )
            else:
                st.info(
                    t("No intervention for this filter.", "Aucune intervention pour ce filtre.")
                )

        with sav_col.card(
            t("Predictive savings in detail", "Détail des économies prédictives"),
            icon=":material/savings:",
            caption=t("Whole city, latest month", "Toute la ville, dernier mois"),
            help=t(
                "Only the interventions approved by the artificial intelligence count.",
                "Seules les interventions approuvées par l'intelligence artificielle comptent.",
            ),
        ) as card:
            sql_popover(card.header_extras, SQL_Q4_SAVINGS, "q4_predictive_savings")
            if len(savings_df):
                s_row = savings_df.iloc[0]
                sav_month_full = month_name(s_row["month"])
                total_pred = int(s_row["interventions"] or 0)
                approved_cnt = int(s_row["approved"] or 0)
                rejected_cnt = max(0, total_pred - approved_cnt)
                approval_rate = (100.0 * approved_cnt / total_pred) if total_pred else 0.0
                sav_amount = float(s_row["savings_tnd"] or 0.0)
                st.table(
                    {
                        t("Month", "Mois"): sav_month_full,
                        t("Predictive interventions", "Interventions prédictives"): num(total_pred),
                        t(
                            "Approved by the artificial intelligence",
                            "Approuvées par l'intelligence artificielle",
                        ): f"{num(approved_cnt)} ({pct(approval_rate)})",
                        t("Rejected, not counted", "Rejetées, non comptées"): num(rejected_cnt),
                        t("Estimated savings", "Économies estimées"): (
                            f"{num(sav_amount, 2)} dinars"
                        ),
                        t("Calculation", "Calcul"): t(
                            "Mean curative cost for the same sensor type, minus actual cost",
                            "Coût curatif moyen pour le même type de capteur, moins le coût réel",
                        ),
                    },
                    border="horizontal",
                    alt=t("Predictive savings in detail.", "Détail des économies prédictives."),
                )
            else:
                st.info(
                    t(
                        "No predictive intervention in the latest month.",
                        "Aucune intervention prédictive pour le dernier mois.",
                    )
                )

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
            t("The 15 most engaged citizens", "Les 15 citoyens les plus engagés"),
            icon=":material/leaderboard:",
            caption=t(
                "Whole city, score out of 100, fictional people",
                "Toute la ville, score sur 100, personnes fictives",
            ),
            help=t(
                "The score measures how involved a citizen is in ecology.",
                "Le score mesure l'engagement écologique d'un citoyen.",
            ),
        ) as card:
            sql_popover(card.header_extras, SQL_Q3_CITIZENS, "q3_engaged_citizens")
            if len(citizens_df):
                top15 = citizens_df.head(15).copy()
                top15["engagement_score"] = top15["engagement_score"].astype(float)
                top15["consultations"] = top15["consultations"].astype(int)
                dup_names = set(top15["name"][top15["name"].duplicated(keep=False)])
                top15["display_name"] = top15.apply(
                    lambda r: (
                        f"{r['name']} ({t('number', 'numéro')} {int(r['citizen_id'])})"
                        if r["name"] in dup_names
                        else r["name"]
                    ),
                    axis=1,
                )
                top15["value_label"] = top15["engagement_score"].map(lambda v: num(v, 1))
                top15 = top15.sort_values(["engagement_score", "citizen_id"], ascending=True)
                eng_spec = {
                    "dataset": {
                        "source": top15[
                            ["display_name", "engagement_score", "consultations", "value_label"]
                        ]
                    },
                    "tooltip": {
                        "trigger": "axis",
                        "axisPointer": {"type": "shadow"},
                        "formatter": (
                            "{@display_name} : {@value_label} / 100 "
                            "({@consultations} consultations)"
                        ),
                    },
                    "grid": build_base_echarts_grid(left=8, right=40, top=16, bottom=12),
                    "xAxis": {"type": "value", "min": 0, "max": 100},
                    "yAxis": {"type": "category", "axisTick": {"show": False}},
                    "series": [
                        {
                            "name": "Score",
                            "type": "bar",
                            "barMaxWidth": 18,
                            "itemStyle": {"color": BRAND_PRIMARY},
                            "label": {
                                "show": True,
                                "position": "right",
                                "formatter": "{@value_label}",
                            },
                            "encode": {"x": "engagement_score", "y": "display_name"},
                        }
                    ],
                }
                st.echarts_chart(
                    eng_spec,
                    height=400,
                    alt=t(
                        "The 15 highest engagement scores.", "Les 15 meilleurs scores d'engagement."
                    ),
                )
            else:
                st.info(t("No citizen available.", "Aucun citoyen disponible."))

        with mob_col.card(
            t("Transport used by citizens", "Transports utilisés par les citoyens"),
            icon=":material/directions_bike:",
            caption=t(
                "Whole city, number of citizens, several answers possible",
                "Toute la ville, nombre de citoyens, plusieurs réponses possibles",
            ),
        ) as card:
            sql_popover(card.header_extras, SQL_CITIZEN_MOBILITY)
            if len(mobility_df):
                mob_plot = mobility_df.copy()
                mob_plot["mode_label"] = mob_plot["mode"].map(lambda m: MOBILITY_LABELS.get(m, m))
                mob_plot = mob_plot.sort_values("citizens", ascending=True)
                mob_spec = {
                    "dataset": {"source": mob_plot[["mode_label", "citizens"]]},
                    "tooltip": {
                        "trigger": "axis",
                        "axisPointer": {"type": "shadow"},
                        "formatter": "{@mode_label} : {@citizens}",
                    },
                    "grid": build_base_echarts_grid(left=8, right=40, top=16, bottom=12),
                    "xAxis": {"type": "value", "minInterval": 1},
                    "yAxis": {"type": "category", "axisTick": {"show": False}},
                    "series": [
                        {
                            "name": t("Citizens", "Citoyens"),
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
                    alt=t(
                        "Number of citizens for each means of transport.",
                        "Nombre de citoyens pour chaque moyen de transport.",
                    ),
                )
            else:
                st.info(t("No transport data available.", "Aucune donnée de transport disponible."))

        with st.card(
            t("The 20 most engaged citizens", "Les 20 citoyens les plus engagés"),
            icon=":material/groups:",
            caption=t("Whole city, fictional people", "Toute la ville, personnes fictives"),
            help=t(
                "Citizens are not linked to a district, so the filter does not apply.",
                "Les citoyens ne sont pas liés à un arrondissement : le filtre ne s'applique pas.",
            ),
        ) as card:
            sql_popover(card.header_extras, SQL_Q3_CITIZENS, "q3_engaged_citizens")
            if len(citizens_df):
                c_tbl = citizens_df.copy()
                c_tbl["engagement_score"] = c_tbl["engagement_score"].astype(float)
                c_tbl["consultations"] = c_tbl["consultations"].astype(int)
                st.dataframe(
                    c_tbl.style.format({"engagement_score": lambda v: num(v, 1)}),
                    hide_index=True,
                    column_config={
                        "citizen_id": st.column_config.NumberColumn(
                            t("Number", "Numéro"), format="%d"
                        ),
                        "name": st.column_config.TextColumn(t("Citizen", "Citoyen"), pinned=True),
                        "engagement_score": st.column_config.NumberColumn(
                            t("Engagement score out of 100", "Score d'engagement sur 100")
                        ),
                        "consultations": st.column_config.NumberColumn(
                            t("Consultations attended", "Consultations suivies"), format="%d"
                        ),
                    },
                    alt=t("The 20 most engaged citizens.", "Les 20 citoyens les plus engagés."),
                )
            else:
                st.info(t("No citizen available.", "Aucun citoyen disponible."))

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
            t("Last position of the vehicles", "Dernière position des véhicules"),
            icon=":material/my_location:",
            caption=t(
                f"All {len(positions_df)} autonomous vehicles, simulated positions",
                f"Les {len(positions_df)} véhicules autonomes, positions simulées",
            ),
            help=t(
                "The filter does not apply to this map. The map needs internet.",
                "Le filtre ne s'applique pas à cette carte. La carte a besoin d'internet.",
            ),
        ) as card:
            sql_popover(card.header_extras, SQL_VEHICLE_POSITIONS)
            if len(positions_df):
                pos_plot = positions_df.copy()
                type_col = t("Vehicle type", "Type de véhicule")
                energy_col_name = t("Energy", "Énergie")
                seen_col = t("Last position", "Dernière position")
                pos_plot[type_col] = pos_plot["vehicle_type"].map(
                    lambda t: VEHICLE_TYPE_LABELS.get(t, t)
                )
                pos_plot[energy_col_name] = pos_plot["energy"].map(
                    lambda e: ENERGY_LABELS.get(e, e)
                )
                pos_plot[seen_col] = pos_plot["ts"].map(format_tunis_ts)
                fig_fleet = px.scatter_map(
                    pos_plot,
                    lat="latitude",
                    lon="longitude",
                    color=type_col,
                    color_discrete_map=VEHICLE_COLORS,
                    category_orders={type_col: list(VEHICLE_COLORS)},
                    hover_name="license_plate",
                    hover_data={
                        type_col: True,
                        energy_col_name: True,
                        seen_col: True,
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
                    alt=t(
                        "Map of the last position of each vehicle.",
                        "Carte de la dernière position de chaque véhicule.",
                    ),
                )
                st.caption(
                    t(
                        "One dot per vehicle. The map needs internet.",
                        "Un point par véhicule. La carte a besoin d'internet.",
                    )
                )
            else:
                st.info(t("No vehicle position available.", "Aucune position disponible."))

        energy_caption = (
            t(
                "Trips from or to the selected districts",
                "Trajets depuis ou vers les arrondissements choisis",
            )
            if is_filtered
            else t(
                "All trips, compared with a petrol car",
                "Tous les trajets, par rapport à une voiture à essence",
            )
        )
        with energy_col.card(
            t("Carbon dioxide (CO₂) saved by energy", "Dioxyde de carbone (CO₂) évité par énergie"),
            icon=":material/eco:",
            caption=energy_caption,
        ) as card:
            sql_popover(card.header_extras, SQL_ENERGY_SAVINGS)
            if len(energy_df):
                en_plot = energy_df.copy()
                en_plot["value_label"] = en_plot["co2_saved_kg"].map(lambda v: num(v, 1) + " kg")
                en_plot["energy_label"] = en_plot["energy"].map(lambda e: ENERGY_LABELS.get(e, e))
                en_spec = {
                    "dataset": {
                        "source": en_plot[["energy_label", "co2_saved_kg", "trips", "value_label"]]
                    },
                    "tooltip": {
                        "trigger": "axis",
                        "axisPointer": {"type": "shadow"},
                        "formatter": "{@energy_label} : {@value_label} ({@trips} "
                        + t("trips)", "trajets)"),
                    },
                    "grid": build_base_echarts_grid(left=8, right=16, top=28, bottom=12),
                    "xAxis": {"type": "category", "axisTick": {"show": False}},
                    "yAxis": {"type": "value", "axisLabel": {"formatter": "%,.0f kg"}},
                    "series": [
                        {
                            "name": t("CO₂ saved", "CO₂ évité"),
                            "type": "bar",
                            "barMaxWidth": 56,
                            "itemStyle": {"color": BRAND_PRIMARY},
                            "label": {
                                "show": True,
                                "position": "top",
                                "formatter": "{@value_label}",
                            },
                            "encode": {"x": "energy_label", "y": "co2_saved_kg"},
                        }
                    ],
                }
                st.echarts_chart(
                    en_spec,
                    height=340,
                    alt=t(
                        "Carbon dioxide saved by electric, hybrid and hydrogen vehicles.",
                        "Dioxyde de carbone évité par les véhicules électriques, hybrides et à "
                        "hydrogène.",
                    ),
                )
                st.caption(
                    t(
                        "Simulated trips on real roads, with published emission factors.",
                        "Trajets simulés sur de vraies routes, avec des facteurs d'émission "
                        "publiés.",
                    )
                )
            else:
                st.info(t("No trip for this filter.", "Aucun trajet pour ce filtre."))

        trips_caption = (
            t(
                "Trips from or to the selected districts",
                "Trajets depuis ou vers les arrondissements choisis",
            )
            if is_filtered
            else t(
                "Whole city, ranked by carbon dioxide (CO₂) saved",
                "Toute la ville, classés selon le dioxyde de carbone (CO₂) évité",
            )
        )
        with st.card(
            t("The 20 trips that save the most", "Les 20 trajets les plus économes"),
            icon=":material/route:",
            caption=trips_caption,
        ) as card:
            sql_popover(card.header_extras, SQL_Q5_TRIPS, "q5_top_trips")
            if len(top_trips_df):
                t_tbl = top_trips_df.copy()
                t_tbl["vehicle_type"] = t_tbl["vehicle_type"].map(
                    lambda v: VEHICLE_TYPE_LABELS.get(v, v)
                )
                t_tbl["energy"] = t_tbl["energy"].map(lambda e: ENERGY_LABELS.get(e, e))
                t_tbl["corridor"] = t_tbl.apply(
                    lambda r: f"{r['origin']} → {r['destination']}", axis=1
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
                    display_trips.style.format(
                        {
                            "duration_min": lambda v: f"{num(v)} minutes",
                            "co2_saved_kg": lambda v: f"{num(v, 3)} kg",
                        }
                    ),
                    hide_index=True,
                    column_config={
                        "license_plate": st.column_config.TextColumn(
                            t("Number plate", "Immatriculation"), pinned=True
                        ),
                        "vehicle_type": st.column_config.TextColumn(
                            t("Vehicle type", "Type de véhicule")
                        ),
                        "energy": st.column_config.TextColumn(t("Energy", "Énergie")),
                        "corridor": st.column_config.TextColumn(t("Trip", "Trajet")),
                        "started_at": st.column_config.DatetimeColumn(
                            t("Start, Tunis time", "Départ, heure de Tunis"),
                            format=t("D MMMM YYYY, HH:mm", "DD/MM/YYYY HH:mm"),
                            timezone=TUNIS_TZ,
                        ),
                        "duration_min": st.column_config.NumberColumn(t("Duration", "Durée")),
                        "co2_saved_kg": st.column_config.NumberColumn(t("CO₂ saved", "CO₂ évité")),
                    },
                    alt=t(
                        "The 20 trips that save the most carbon dioxide.",
                        "Les 20 trajets qui évitent le plus de dioxyde de carbone.",
                    ),
                )
            else:
                st.info(t("No trip for this filter.", "Aucun trajet pour ce filtre."))

# === Tab 6: Live replay (stored readings played back, nothing is written) ===


def toggle_replay() -> None:
    st.session_state.replay_playing = not st.session_state.replay_playing
    st.session_state.replay_last = time.time()


def restart_replay() -> None:
    st.session_state.replay_step = 0
    st.session_state.replay_last = time.time()


def load_replay(start: pd.Timestamp) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Readings and abnormal readings, from one day before the start to seven days after."""
    period = (start - pd.Timedelta(hours=24), start + pd.Timedelta(hours=REPLAY_HOURS))
    readings = run_query(SQL_REPLAY, period)
    abnormal = run_query(SQL_REPLAY_ABNORMAL, period)
    for frame in (readings, abnormal):
        frame["ts"] = pd.to_datetime(frame["ts"], utc=True).dt.tz_convert(TUNIS_TZ)
        frame["value"] = frame["value"].astype(float)
    return readings, abnormal


def show_replay(
    start: pd.Timestamp, seconds: int, hours_per_step: int, sensor_type: str, district: str
) -> None:
    """Draws one moment. While playing, Streamlit calls this again every few seconds."""
    readings, abnormal = load_replay(start)
    state = st.session_state
    last_step = int((readings["ts"].max() - start) / pd.Timedelta(hours=1))
    now = time.time()
    # A click elsewhere on the page also redraws: only move forward when the time has come.
    if state.replay_playing and now - state.replay_last >= 0.8 * seconds:
        state.replay_step += hours_per_step
        state.replay_last = now
    state.replay_step = min(state.replay_step, last_step)
    moment = start + pd.Timedelta(hours=state.replay_step)
    before_moment = moment - pd.Timedelta(hours=hours_per_step)

    readings = readings[readings["district"].isin(active_districts)]
    abnormal = abnormal[abnormal["district"].isin(active_districts)]
    keys = ["district", "type_code"]
    current = readings[readings["ts"] == moment].set_index(keys)["value"]
    previous = readings[readings["ts"] == before_moment].set_index(keys)["value"]
    alerts_now = set(
        abnormal[(abnormal["ts"] > before_moment) & (abnormal["ts"] <= moment)][keys].itertuples(
            index=False, name=None
        )
    )

    with st.grid(3, min_column_width=190, gap="medium"):
        st.metric(
            t("Time shown", "Heure affichée"),
            format_tunis_ts(moment),
            t(
                f"hour {state.replay_step} of {last_step}",
                f"heure {state.replay_step} sur {last_step}",
            ),
            delta_color="off",
            delta_arrow="off",
            border=True,
        )
        st.metric(
            t("Readings received", "Mesures reçues"),
            f"{len(current)} / {len(active_districts) * len(SENSOR_TYPE_LABELS)}",
            t("this hour", "cette heure"),
            delta_color="off",
            delta_arrow="off",
            border=True,
        )
        st.metric(
            t("Sensors with an abnormal reading", "Capteurs avec une mesure anormale"),
            len(alerts_now),
            t("since the previous step", "depuis l'étape précédente"),
            delta_color="off",
            delta_arrow="off",
            border=True,
        )
    if state.replay_step == last_step:
        st.info(t("End of the replay. Press Restart.", "Fin du rejeu. Appuyez sur Recommencer."))

    units = readings.drop_duplicates("type_code").set_index("type_code")["unit"]
    headers = {
        code: f"{label} ({UNIT_LABELS.get(units.get(code), units.get(code))})"
        for code, label in SENSOR_TYPE_LABELS.items()
    }

    def cell(place: str, code: str) -> str:
        value, before = current.get((place, code)), previous.get((place, code))
        if value is None:
            return t("no reading", "aucune mesure")
        if before is None or round(value - before, 1) == 0:
            return f"{num(value, 1)}  ="
        return f"{num(value, 1)}  {'▲' if value > before else '▼'} {num(value - before, 1, True)}"

    grid = pd.DataFrame(
        {name: [cell(place, code) for place in active_districts] for code, name in headers.items()},
        index=pd.Index(active_districts, name=t("District", "Arrondissement")),
    )
    red = f"background-color: #FDECEC; color: {SEMANTIC_RED}; font-weight: 600"
    colours = pd.DataFrame(
        {
            name: [red if (place, code) in alerts_now else "" for place in active_districts]
            for code, name in headers.items()
        },
        index=grid.index,
    )
    with st.card(
        t("All sensors at the time shown", "Tous les capteurs à l'heure affichée"),
        icon=":material/grid_view:",
        caption=t(
            "Value and change since the previous step. Red: abnormal reading during this step.",
            "Valeur et variation depuis l'étape précédente. Rouge : mesure anormale pendant "
            "cette étape.",
        ),
    ) as card:
        sql_popover(card.header_extras, SQL_REPLAY)
        st.dataframe(
            grid.style.apply(lambda _: colours, axis=None),
            height="auto",
            key="replay_grid",
            alt=t("Current value of every sensor.", "Valeur actuelle de chaque capteur."),
        )

    curve_col, alert_col = st.columns([3, 2])
    unit = UNIT_LABELS.get(units.get(sensor_type), units.get(sensor_type))
    with curve_col.card(
        f"{SENSOR_TYPE_LABELS[sensor_type]}, {district}",
        icon=":material/show_chart:",
        caption=t(f"Last 24 hours, in {unit}", f"Dernières 24 heures, en {unit}"),
    ):
        chosen = (readings["type_code"] == sensor_type) & (readings["district"] == district)
        series = readings[chosen].set_index("ts")["value"]
        hours = pd.date_range(end=moment, periods=25, freq="h")
        odd_hours = set(
            abnormal[(abnormal["type_code"] == sensor_type) & (abnormal["district"] == district)][
                "ts"
            ]
        )
        curve = pd.DataFrame({"value": series.reindex(hours)})
        curve["hour"] = [t(f"{h:%H}:00", f"{h.hour} h") for h in hours]

        line = {
            "name": t("Reading", "Mesure"),
            "type": "line",
            "showSymbol": False,
            "data": [None if pd.isna(v) else v for v in curve["value"]],
            "lineStyle": {"width": 2.5, "color": BRAND_PRIMARY},
            "itemStyle": {"color": BRAND_PRIMARY},
        }
        if sensor_type == "air_quality":
            line["markLine"] = {
                "silent": True,
                "symbol": ["none", "none"],
                "lineStyle": {"color": SEMANTIC_ORANGE, "type": "dashed"},
                "label": {"formatter": t("Limit 15", "Limite 15"), "position": "insideEndTop"},
                "data": [{"yAxis": WHO_PM25_LIMIT}],
            }
        # The scale covers the whole replay, so the curve moves but the axis does not jump.
        top = float(series.max()) if len(series) else 1.0
        st.echarts_chart(
            {
                "animation": False,
                "legend": {"top": 0, "left": 0, "icon": "roundRect", "itemWidth": 10},
                "tooltip": {"trigger": "axis"},
                "grid": build_base_echarts_grid(left=8, right=24, top=40, bottom=12),
                "xAxis": {
                    "type": "category",
                    "data": curve["hour"].tolist(),
                    "axisLabel": {"interval": 3},
                },
                "yAxis": {"type": "value", "min": 0, "max": math.ceil(top * 1.05 / 10) * 10},
                "series": [
                    line,
                    {
                        "name": t("Abnormal", "Anormale"),
                        "type": "scatter",
                        "symbolSize": 11,
                        "itemStyle": {"color": SEMANTIC_RED},
                        "data": [
                            v if h in odd_hours else None
                            for h, v in zip(hours, line["data"], strict=True)
                        ],
                    },
                ],
            },
            height=290,
            key="replay_curve",
            alt=t("Last 24 hours of one sensor.", "Dernières 24 heures d'un capteur."),
        )
    with alert_col.card(
        t("Alerts", "Alertes"),
        icon=":material/warning:",
        caption=t(
            "Abnormal readings of the last 24 hours", "Mesures anormales des dernières 24 heures"
        ),
        help=t(
            "A reading is abnormal when it is more than 3 standard deviations away from the "
            "usual value of the same sensor at the same hour.",
            "Une mesure est anormale quand elle s'éloigne de plus de 3 écarts-types de la "
            "valeur habituelle du même capteur à la même heure.",
        ),
    ):
        recent = abnormal[
            (abnormal["ts"] <= moment) & (abnormal["ts"] > moment - pd.Timedelta(hours=24))
        ].sort_values(["ts", "value"], ascending=False)
        if len(recent):
            st.dataframe(
                pd.DataFrame(
                    {
                        t("Hour", "Heure"): [
                            t(f"{ts.day} {ts:%B}, {ts:%H}:00", f"{ts:%d/%m} {ts.hour} h")
                            for ts in recent["ts"]
                        ],
                        t("District", "Arrondissement"): recent["district"].tolist(),
                        t("Reading", "Mesure"): [
                            f"{num(r.value, 1)} {UNIT_LABELS.get(r.unit, r.unit)}"
                            for r in recent.itertuples()
                        ],
                    }
                ),
                hide_index=True,
                height=290,
                key="replay_alerts",
                alt=t("Recent alerts.", "Alertes récentes."),
            )
        else:
            st.info(t("No alert.", "Aucune alerte."), icon=":material/check_circle:")


if live_tab.open:
    with live_tab:
        bounds = run_query(SQL_REPLAY_BOUNDS).iloc[0]
        # Set before the widgets, so that the choices survive a change of tab.
        for key, value in {
            "replay_day": bounds["worst_day"],
            "replay_seconds": 3,
            "replay_hours": 3,
            "replay_type": "air_quality",
            "replay_district": "Sousse Medina",
            "replay_playing": False,
            "replay_step": 0,
            "replay_last": 0.0,
        }.items():
            st.session_state[key] = st.session_state.get(key, value)
        if st.session_state.replay_district not in active_districts:
            st.session_state.replay_district = active_districts[0]

        st.caption(
            t(
                "**Replay of stored data, not physical sensors.** Every sensor gives one reading "
                "per hour, and you choose how many hours each step covers. Air quality is real "
                "model data, the other sensors are simulated. Nothing is written to the database.",
                "**Rejeu de données enregistrées, et non de capteurs physiques.** Chaque capteur "
                "donne une mesure par heure, et vous choisissez le nombre d'heures par étape. La "
                "qualité de l'air vient de données réelles, issues d'un modèle ; les autres "
                "capteurs sont simulés. Rien n'est écrit dans la base de données.",
            )
        )
        with st.container(horizontal=True, vertical_alignment="bottom", gap="medium"):
            playing = st.session_state.replay_playing
            st.button(
                "Pause" if playing else t("Start", "Démarrer"),
                icon=":material/pause:" if playing else ":material/play_arrow:",
                type="primary",
                key="replay_toggle",
                on_click=toggle_replay,
            )
            st.button(
                t("Restart", "Recommencer"),
                icon=":material/replay:",
                key="replay_restart",
                on_click=restart_replay,
            )
            st.segmented_control(
                t("Hours per step", "Heures par étape"),
                [1, 3, 6],
                required=True,
                key="replay_hours",
            )
            st.segmented_control(
                t("Seconds per step", "Secondes par étape"),
                [3, 5, 10],
                required=True,
                key="replay_seconds",
            )
            st.date_input(
                t("Start day, at 12:00", "Jour de départ, à 12 h"),
                min_value=bounds["first_day"],
                max_value=bounds["last_day"],
                format=t("YYYY-MM-DD", "DD/MM/YYYY"),
                key="replay_day",
                on_change=restart_replay,
                width=150,
                help=t(
                    "The first choice is the day of the worst pollution peak.",
                    "Le premier choix est le jour du plus fort pic de pollution.",
                ),
            )
            st.selectbox(
                t("Sensor on the curve", "Capteur sur la courbe"),
                list(SENSOR_TYPE_LABELS),
                format_func=SENSOR_TYPE_LABELS.get,
                key="replay_type",
                width=150,
            )
            st.selectbox(
                t("District", "Arrondissement"), active_districts, key="replay_district", width=150
            )

        speed = st.session_state.replay_seconds
        st.fragment(show_replay, run_every=speed if playing else None)(
            pd.Timestamp(st.session_state.replay_day).tz_localize(TUNIS_TZ)
            + pd.Timedelta(hours=12),
            speed,
            st.session_state.replay_hours,
            st.session_state.replay_type,
            st.session_state.replay_district,
        )

# ---------------------------------------------------------------------------
# Collapsed bottom expander: data quality and daily report
# ---------------------------------------------------------------------------

dq_expander = st.expander(
    t("Data quality and daily report", "Qualité des données et rapport quotidien"),
    icon=":material/fact_check:",
    expanded=False,
    key="data_quality_expander",
    on_change="rerun",
)
if dq_expander.open:
    with dq_expander:
        counts_col, rejects_col = st.columns([1, 1.15])

        with counts_col.card(
            t("Size of each table", "Taille de chaque table"),
            icon=":material/table_rows:",
            caption=t("The 15 tables of the database", "Les 15 tables de la base de données"),
        ):
            union_sql = " UNION ALL ".join(
                f"SELECT '{tbl}' AS table_name, count(*)::int AS row_count FROM {tbl}"
                for tbl in ALL_TABLES
            )
            counts_df = run_query(f"{union_sql} ORDER BY table_name")
            counts_df.insert(1, "content", counts_df["table_name"].map(ALL_TABLES))
            st.dataframe(
                counts_df.style.format({"row_count": num}),
                hide_index=True,
                height=320,
                column_config={
                    "table_name": st.column_config.TextColumn("Table", pinned=True),
                    "content": st.column_config.TextColumn(t("Content", "Contenu")),
                    "row_count": st.column_config.NumberColumn(t("Rows", "Lignes")),
                },
                alt=t("Number of rows in each table.", "Nombre de lignes dans chaque table."),
            )

        with rejects_col.card(
            t("Rejected rows", "Lignes rejetées"),
            icon=":material/filter_alt_off:",
            caption=t(
                "Faulty rows refused during loading", "Lignes fautives refusées au chargement"
            ),
        ):
            rejects_path = Path("data/rejects.csv")
            if rejects_path.exists():
                rejects_df = pd.read_csv(rejects_path)
                if len(rejects_df) and {"table", "reason"}.issubset(rejects_df.columns):
                    rejects_df["reason"] = rejects_df["reason"].map(
                        lambda r: REJECT_LABELS.get(r, r)
                    )
                    rj_summary = (
                        rejects_df.groupby(["table", "reason"])
                        .size()
                        .reset_index(name="rejected_rows")
                        .sort_values("rejected_rows", ascending=False)
                    )
                    st.caption(
                        t(
                            f"{len(rejects_df)} rows rejected during the last loading.",
                            f"{len(rejects_df)} lignes rejetées pendant le dernier chargement.",
                        )
                    )
                    st.dataframe(
                        rj_summary,
                        hide_index=True,
                        height="auto",
                        column_config={
                            "table": st.column_config.TextColumn("Table"),
                            "reason": st.column_config.TextColumn(t("Reason", "Motif")),
                            "rejected_rows": st.column_config.NumberColumn(t("Number", "Nombre")),
                        },
                        alt=t("Rejected rows by reason.", "Lignes rejetées par motif."),
                    )
                else:
                    st.caption(t("No row was rejected.", "Aucune ligne n'a été rejetée."))
            else:
                st.caption(
                    t(
                        "File not found. Run `uv run python -m src.etl` to create it.",
                        "Fichier introuvable. Lancez `uv run python -m src.etl` pour le créer.",
                    )
                )

        with st.card(
            t("Latest daily air report", "Dernier rapport quotidien de l'air"),
            icon=":material/description:",
            caption=t("Last complete day", "Dernier jour complet"),
        ):
            reports_dir = Path("data/reports")
            # The strict date pattern ignores files left by older versions of the project.
            prefix = t("air_quality", "qualite_air")
            reports = sorted(reports_dir.glob(f"{prefix}_????-??-??.md"))
            if reports:
                latest_report = reports[-1]
                report_bytes = latest_report.read_bytes()
                report_text = report_bytes.decode("utf-8", errors="replace")
                st.caption(t("File: ", "Fichier : ") + f"`{latest_report.name}`")
                st.download_button(
                    t("Download the report", "Télécharger le rapport"),
                    data=report_bytes,
                    file_name=latest_report.name,
                    mime="text/markdown",
                    icon=":material/download:",
                    width="stretch",
                )
                st.markdown(report_text.replace("# ", "##### ", 1))
            else:
                st.caption(
                    t(
                        "No report yet. Run `uv run python -m src.daily_report` to write it.",
                        "Pas encore de rapport. Lancez `uv run python -m src.daily_report` "
                        "pour l'écrire.",
                    )
                )
