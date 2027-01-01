"""Tests against the PostgreSQL container. Everything is rolled back at the end."""

from datetime import datetime, timedelta, timezone

import pandas as pd
import pytest
from psycopg import errors

from src.db import connect
from src.etl import TABLES, load, transform
from src.generate_data import REAL_DIR, generate

TUNIS = timezone(timedelta(hours=1))


@pytest.fixture(scope="module")
def dataset():
    return transform(generate())


@pytest.fixture(scope="module")
def loaded(dataset):
    conn = connect()
    conn.execute("SELECT 1")  # opens a transaction, so that load() does not commit
    load(conn, dataset[0])
    conn.execute("SET CONSTRAINTS ALL IMMEDIATE")  # checks the two-technician rule now
    conn.execute("SET CONSTRAINTS ALL DEFERRED")
    yield conn
    conn.rollback()
    conn.close()


@pytest.fixture
def conn(loaded):
    with loaded.transaction(force_rollback=True):
        yield loaded


def rows(conn, sql):
    return conn.execute(sql).fetchall()


def counts(conn):
    return {t: rows(conn, f"SELECT count(*) FROM {t}")[0][0] for t in TABLES}


# ETL -----------------------------------------------------------------------

def test_etl_rejects_each_kind_of_dirty_row(dataset):
    found = dataset[1].groupby(["table", "reason"]).size().to_dict()
    assert found == {
        ("sensor_reading", "duplicate"): 20,
        ("sensor_reading", "unknown sensor"): 1,
        ("sensor_reading", "missing value"): 10,
        ("sensor_reading", "negative value"): 10,
        ("intervention", "needs a performer and a validator"): 1,
        ("intervention_technician", "needs a performer and a validator"): 1,
    }


def test_real_pm25_is_loaded_unchanged(conn):
    real = pd.read_csv(REAL_DIR / "air_quality.csv", parse_dates=["ts"])
    expected = {(r.district_id, r.ts.to_pydatetime()): r.pm2_5 for r in real.itertuples()}
    stored = {(d, ts): value for d, ts, value in rows(conn, """
        SELECT s.district_id, r.ts, r.value
        FROM sensor_reading r JOIN sensor s USING (sensor_id)
        WHERE s.type_code = 'air_quality'""")}
    assert stored == expected


def test_etl_can_be_run_twice(conn, dataset):
    before = counts(conn)
    load(conn, dataset[0])
    assert counts(conn) == before == {t: len(dataset[0][t]) for t in TABLES}
    conn.execute("SET CONSTRAINTS ALL IMMEDIATE")


# Specification rules -------------------------------------------------------

NEW_INTERVENTION = """
    INSERT INTO intervention
    SELECT 999, sensor_id, now(), 'corrective', 30, 100, 1, 'approved', 0.9 FROM sensor LIMIT 1
"""


@pytest.mark.parametrize("roles", [[], ["performer"], ["performer", "performer"]])
def test_intervention_needs_performer_and_validator(conn, roles):
    conn.execute(NEW_INTERVENTION)
    for technician, role in enumerate(roles, 1):
        conn.execute("INSERT INTO intervention_technician VALUES (999, %s, %s)",
                     (technician, role))
    with pytest.raises(errors.CheckViolation):
        conn.execute("SET CONSTRAINTS ALL IMMEDIATE")


def test_technician_cannot_validate_own_work(conn):
    conn.execute(NEW_INTERVENTION)
    conn.execute("INSERT INTO intervention_technician VALUES (999, 1, 'performer')")
    with pytest.raises(errors.UniqueViolation):
        conn.execute("INSERT INTO intervention_technician VALUES (999, 1, 'validator')")


def test_validator_cannot_be_removed(conn):
    conn.execute("DELETE FROM intervention_technician "
                 "WHERE intervention_id = 1 AND role = 'validator'")
    with pytest.raises(errors.CheckViolation):
        conn.execute("SET CONSTRAINTS ALL IMMEDIATE")


# Business questions, compared with the same calculation in pandas -----------

def test_q1_polluted_zones(conn, dataset):
    data = dataset[0]
    r = data["sensor_reading"].merge(data["sensor"], on="sensor_id")
    r = r.merge(data["district"], on="district_id")
    ts = r["ts"].map(datetime.fromisoformat)
    r = r[(r["type_code"] == "air_quality") & (ts > ts.max() - timedelta(hours=24))]
    expected = r.groupby("name")["value"].mean()
    result = rows(conn, "SELECT district, avg_pm25 FROM q1_polluted_zones")
    assert {d for d, _ in result} == set(expected.index)
    for district, mean in result:
        assert float(mean) == pytest.approx(expected[district], abs=0.051)
    assert [m for _, m in result] == sorted((m for _, m in result), reverse=True)


def test_q2_sensor_availability(conn, dataset):
    s = dataset[0]["sensor"].merge(dataset[0]["district"], on="district_id")
    expected = (s["status"] == "active").groupby(s["name"]).mean() * 100
    result = dict(rows(conn, "SELECT district, availability_pct FROM q2_sensor_availability"))
    assert len(result) == 6
    for district, pct in result.items():
        assert float(pct) == pytest.approx(expected[district], abs=0.051)


def test_q3_engaged_citizens(conn, dataset):
    scores = [float(r[0]) for r in rows(conn, "SELECT engagement_score FROM q3_engaged_citizens")]
    assert scores == sorted(dataset[0]["citizen"]["engagement_score"], reverse=True)


def test_q4_predictive_savings(conn, dataset):
    i = dataset[0]["intervention"].merge(dataset[0]["sensor"], on="sensor_id")
    curative = i[i["nature"] == "curative"].groupby("type_code")["cost_tnd"].mean()
    done = i["performed_at"].map(datetime.fromisoformat)
    start = done.max().astimezone(TUNIS).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    month = i[(i["nature"] == "predictive") & (done >= start)]
    ok = month[month["ai_verdict"] == "approved"]
    expected = (ok["type_code"].map(curative) - ok["cost_tnd"]).sum()
    [(_, total, approved, savings)] = rows(conn, "SELECT * FROM q4_predictive_savings")
    assert (total, approved) == (len(month), len(ok))
    assert float(savings) == pytest.approx(expected, abs=0.01)


def test_q5_top_trips(conn, dataset):
    best = rows(conn, "SELECT co2_saved_kg FROM q5_top_trips LIMIT 1")[0][0]
    assert float(best) == dataset[0]["trip"]["co2_saved_kg"].max()


def test_analytical_views(conn):
    lags = dict(rows(conn, "SELECT * FROM a1_traffic_pollution_lag"))
    assert list(lags) == [0, 1, 2, 3, 4]
    assert all(-1 <= value <= 1 for value in lags.values())
    assert rows(conn, "SELECT count(*) FROM a2_sensor_anomalies")[0][0] > 0


def test_ci_turns_red():
    assert 1 + 1 == 3
