-- Task 9c: one view per business question, plus two analytical views.
-- "Last 24 hours" and "this month" are relative to the latest loaded data, not to
-- now(), so the results do not become empty when the dataset gets older.

-- Q1. Most polluted zones over the last 24 hours
CREATE VIEW q1_polluted_zones AS
SELECT d.name AS district,
       round(avg(r.value)::numeric, 1) AS avg_pm25,
       round(max(r.value)::numeric, 1) AS max_pm25
FROM sensor_reading r
JOIN sensor s   USING (sensor_id)
JOIN district d USING (district_id)
WHERE s.type_code = 'air_quality'
  AND r.ts > (SELECT max(ts) FROM sensor_reading) - INTERVAL '24 hours'
GROUP BY d.name
ORDER BY avg_pm25 DESC;

-- Q2. Sensor availability rate per district
CREATE VIEW q2_sensor_availability AS
SELECT d.name AS district,
       count(*) AS sensors,
       count(*) FILTER (WHERE s.status = 'active') AS active,
       round(100.0 * count(*) FILTER (WHERE s.status = 'active') / count(*), 1) AS availability_pct
FROM sensor s
JOIN district d USING (district_id)
GROUP BY d.name
ORDER BY availability_pct DESC, district;

-- Q3. Most engaged citizens
CREATE VIEW q3_engaged_citizens AS
SELECT c.citizen_id, c.name, c.engagement_score,
       count(p.consultation_id) AS consultations
FROM citizen c
LEFT JOIN participation p USING (citizen_id)
GROUP BY c.citizen_id
ORDER BY c.engagement_score DESC, consultations DESC, c.citizen_id;

-- Q4. Predictive interventions of the month and savings generated.
-- Saving = average curative cost for the same sensor type - actual cost.
-- Only interventions approved by the AI validation count towards the savings.
CREATE VIEW q4_predictive_savings AS
WITH curative AS (
    SELECT s.type_code, avg(i.cost_tnd) AS avg_cost
    FROM intervention i JOIN sensor s USING (sensor_id)
    WHERE i.nature = 'curative'
    GROUP BY s.type_code
)
SELECT date_trunc('month', i.performed_at)::date AS month,
       count(*) AS interventions,
       count(*) FILTER (WHERE i.ai_verdict = 'approved') AS approved,
       round(sum(c.avg_cost - i.cost_tnd) FILTER (WHERE i.ai_verdict = 'approved'), 2) AS savings_tnd
FROM intervention i
JOIN sensor s USING (sensor_id)
LEFT JOIN curative c USING (type_code)
WHERE i.nature = 'predictive'
  AND i.performed_at >= (SELECT date_trunc('month', max(performed_at)) FROM intervention)
GROUP BY 1;

-- Q5. Trips with the greatest CO2 reduction
CREATE VIEW q5_top_trips AS
SELECT t.license_plate, v.vehicle_type, v.energy,
       o.name AS origin, d.name AS destination,
       t.started_at, t.duration_min, t.co2_saved_kg
FROM trip t
JOIN vehicle v  USING (license_plate)
JOIN district o ON o.district_id = t.origin_id
JOIN district d ON d.district_id = t.destination_id
ORDER BY t.co2_saved_kg DESC, t.started_at DESC, t.license_plate;

-- A1. Does traffic explain pollution, and after how many hours?
CREATE VIEW a1_traffic_pollution_lag AS
WITH hourly AS (
    SELECT s.district_id, r.ts,
           avg(r.value) FILTER (WHERE s.type_code = 'traffic')     AS traffic,
           avg(r.value) FILTER (WHERE s.type_code = 'air_quality') AS pm25
    FROM sensor_reading r JOIN sensor s USING (sensor_id)
    WHERE s.type_code IN ('traffic', 'air_quality')
    GROUP BY s.district_id, r.ts
)
SELECT lag_hours, round(corr(p.pm25, t.traffic)::numeric, 3) AS correlation
FROM generate_series(0, 4) AS lag_hours
CROSS JOIN hourly p
JOIN hourly t ON t.district_id = p.district_id
             AND t.ts = p.ts - make_interval(hours => lag_hours)
GROUP BY lag_hours
ORDER BY lag_hours;

-- A2. Abnormal readings: more than 3 standard deviations away from what the
-- same sensor usually measures at the same hour of the day.
CREATE VIEW a2_sensor_anomalies AS
WITH scored AS (
    SELECT sensor_id, ts, value,
           (value - avg(value) OVER w) / nullif(stddev(value) OVER w, 0) AS z_score
    FROM sensor_reading
    WINDOW w AS (PARTITION BY sensor_id, extract(hour FROM ts))
)
SELECT x.ts, d.name AS district, s.type_code, x.sensor_id::text AS sensor_id,
       round(x.value::numeric, 1) AS value, st.unit, round(x.z_score::numeric, 1) AS z_score
FROM scored x
JOIN sensor s       USING (sensor_id)
JOIN sensor_type st USING (type_code)
JOIN district d     USING (district_id)
WHERE abs(x.z_score) > 3
ORDER BY x.ts DESC;
