"""Task 10: interactive dashboard. Usage: uv run streamlit run dashboard.py"""

import plotly.express as px
import streamlit as st

from src.db import query

st.set_page_config(page_title="Neo-Sousse 2030", layout="wide")
run = st.cache_data(ttl=60)(query)
MAP = {"center": {"lat": 35.85, "lon": 10.61}, "zoom": 9.8, "map_style": "carto-positron"}

st.title("Neo-Sousse 2030")

names = run("SELECT name FROM district ORDER BY name")["name"].tolist()
if not names:
    st.warning("The database is empty. Run the ETL first: uv run python -m src.etl")
    st.stop()
chosen = st.sidebar.multiselect("Districts", names, default=names)
days = st.sidebar.slider("Pollution history (days)", 1, 60, 7)
if not chosen:
    st.info("Select at least one district.")
    st.stop()

zones = run("SELECT * FROM q1_polluted_zones WHERE district = ANY(%s)", (chosen,))
availability = run("SELECT * FROM q2_sensor_availability WHERE district = ANY(%s)", (chosen,))
savings = run("SELECT * FROM q4_predictive_savings")
trips = run("SELECT * FROM q5_top_trips WHERE origin = ANY(%s) OR destination = ANY(%s)",
            (chosen, chosen))

k1, k2, k3, k4 = st.columns(4)
k1.metric("Mean PM2.5, last 24 h",
          f"{zones['avg_pm25'].astype(float).mean():.1f} µg/m³" if len(zones) else "no data")
k2.metric("Sensors available",
          f"{100 * availability['active'].sum() / availability['sensors'].sum():.0f} %")
if len(savings):
    k3.metric(f"Savings {savings['month'][0]:%m/%Y}, whole city",
              f"{savings['savings_tnd'][0] or 0:,.0f} TND")
k4.metric("CO₂ saved by trips", f"{trips['co2_saved_kg'].astype(float).sum():,.0f} kg")

air, sensors, maintenance, citizens, vehicles = st.tabs(
    ["Air quality", "Sensors", "Maintenance", "Citizens", "Vehicles"]
)

with air:
    left, right = st.columns(2)
    points = run(
        """
        SELECT d.name AS district, s.latitude, s.longitude, avg(r.value) AS pm25
        FROM sensor_reading r JOIN sensor s USING (sensor_id) JOIN district d USING (district_id)
        WHERE s.type_code = 'air_quality' AND d.name = ANY(%s)
          AND r.ts > (SELECT max(ts) FROM sensor_reading) - make_interval(days => %s)
        GROUP BY d.name, s.sensor_id
        """, (chosen, days))
    left.subheader(f"Pollution heat map, last {days} days")
    left.plotly_chart(px.density_map(
        points, lat="latitude", lon="longitude", z="pm25", radius=45,
        hover_name="district", color_continuous_scale="YlOrRd", **MAP))
    hourly = run(
        """
        SELECT d.name AS district, extract(hour FROM r.ts)::int AS hour, avg(r.value) AS pm25
        FROM sensor_reading r JOIN sensor s USING (sensor_id) JOIN district d USING (district_id)
        WHERE s.type_code = 'air_quality' AND d.name = ANY(%s)
          AND r.ts > (SELECT max(ts) FROM sensor_reading) - make_interval(days => %s)
        GROUP BY 1, 2 ORDER BY 1, 2
        """, (chosen, days))
    right.subheader("Mean PM2.5 by hour of day")
    right.plotly_chart(px.imshow(
        hourly.pivot(index="district", columns="hour", values="pm25"),
        aspect="auto", color_continuous_scale="YlOrRd", labels={"color": "µg/m³"}))
    st.subheader("Most polluted zones, last 24 hours")
    st.dataframe(zones, hide_index=True)
    st.subheader("Correlation between traffic and pollution, by delay in hours")
    st.plotly_chart(px.bar(run("SELECT * FROM a1_traffic_pollution_lag").astype(float),
                           x="lag_hours", y="correlation"))

with sensors:
    st.subheader("Availability by district")
    st.plotly_chart(px.bar(availability.astype({"availability_pct": float}),
                           x="district", y="availability_pct", range_y=[0, 100]))
    st.subheader("Abnormal readings")
    st.dataframe(run("SELECT * FROM a2_sensor_anomalies WHERE district = ANY(%s) LIMIT 50",
                     (chosen,)), hide_index=True)

with maintenance:
    st.subheader("Predictive interventions of the month")
    st.dataframe(savings, hide_index=True)
    st.subheader("Interventions by nature")
    st.dataframe(run(
        """
        SELECT nature, count(*) AS interventions, round(avg(duration_min)) AS mean_duration_min,
               round(avg(cost_tnd), 2) AS mean_cost_tnd, sum(co2_reduction_kg) AS co2_reduction_kg
        FROM intervention i JOIN sensor s USING (sensor_id) JOIN district d USING (district_id)
        WHERE d.name = ANY(%s) GROUP BY nature ORDER BY nature
        """, (chosen,)), hide_index=True)

with citizens:
    st.subheader("Most engaged citizens")
    st.dataframe(run("SELECT * FROM q3_engaged_citizens LIMIT 20"), hide_index=True)

with vehicles:
    st.subheader("Last known positions")
    st.plotly_chart(px.scatter_map(run(
        """
        SELECT DISTINCT ON (license_plate) license_plate, vehicle_type, ts, latitude, longitude
        FROM vehicle_position JOIN vehicle USING (license_plate)
        ORDER BY license_plate, ts DESC
        """), lat="latitude", lon="longitude", color="vehicle_type", hover_name="license_plate",
        hover_data=["ts"], **MAP))
    st.subheader("Trips with the greatest CO₂ reduction")
    st.dataframe(trips.head(20), hide_index=True)
