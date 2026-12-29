"""Task 11a: extract the CSV files, clean them, load them into PostgreSQL.

The load is a full refresh in one transaction: running it twice gives the same
result, and if anything fails the previous data is kept.
Usage: uv run python -m src.etl
"""

from pathlib import Path

import pandas as pd
import psycopg

from src.db import connect

SOURCE_DIR = Path("data/source")
REJECTS_FILE = Path("data/rejects.csv")

# Table -> key used to find duplicates, in foreign-key order.
TABLES = {
    "district": ["district_id"],
    "owner": ["owner_id"],
    "sensor_type": ["type_code"],
    "sensor": ["sensor_id"],
    "sensor_reading": ["sensor_id", "ts"],
    "technician": ["technician_id"],
    "intervention": ["intervention_id"],
    "intervention_technician": ["intervention_id", "technician_id"],
    "citizen": ["citizen_id"],
    "citizen_mobility": ["citizen_id", "mode"],
    "consultation": ["consultation_id"],
    "participation": ["citizen_id", "consultation_id"],
    "vehicle": ["license_plate"],
    "vehicle_position": ["license_plate", "ts"],
    "trip": ["license_plate", "started_at"],
}


def extract(source_dir: Path = SOURCE_DIR) -> dict[str, pd.DataFrame]:
    return {table: pd.read_csv(source_dir / f"{table}.csv") for table in TABLES}


def transform(data: dict[str, pd.DataFrame]) -> tuple[dict[str, pd.DataFrame], pd.DataFrame]:
    """Return the clean tables and the rejected rows with the reason."""
    data = dict(data)
    rejects = []

    def reject(table: str, bad: pd.Series, reason: str) -> None:
        for row in data[table][bad].astype(str).to_dict("records"):
            rejects.append({"table": table, "reason": reason, "row": row})
        data[table] = data[table][~bad]

    for table, key in TABLES.items():
        reject(table, data[table].duplicated(key), "duplicate")

    readings = data["sensor_reading"]
    reject("sensor_reading", ~readings["sensor_id"].isin(data["sensor"]["sensor_id"]),
           "unknown sensor")
    reject("sensor_reading", data["sensor_reading"]["value"].isna(), "missing value")
    reject("sensor_reading", data["sensor_reading"]["value"] < 0, "negative value")

    roles = data["intervention_technician"].groupby("intervention_id")["role"].nunique()
    complete = roles[roles == 2].index
    for table in ("intervention", "intervention_technician"):
        reject(table, ~data[table]["intervention_id"].isin(complete),
               "needs a performer and a validator")

    data["citizen"] = data["citizen"].assign(
        email=data["citizen"]["email"].str.strip().str.lower()
    )
    return data, pd.DataFrame(rejects, columns=["table", "reason", "row"])


def load(conn: psycopg.Connection, data: dict[str, pd.DataFrame]) -> None:
    with conn.transaction(), conn.cursor() as cur:
        cur.execute(f"TRUNCATE {', '.join(TABLES)}")
        for table in TABLES:
            frame = data[table]
            with cur.copy(f"COPY {table} ({', '.join(frame.columns)}) FROM STDIN") as copy:
                for row in frame.itertuples(index=False, name=None):
                    copy.write_row(row)
        cur.execute("ANALYZE")


if __name__ == "__main__":
    clean, rejected = transform(extract())
    with connect() as connection:
        load(connection, clean)
    rejected.to_csv(REJECTS_FILE, index=False)
    for table in TABLES:
        print(f"{table}: {len(clean[table])} rows loaded")
    print(f"{len(rejected)} rows rejected, see {REJECTS_FILE}")
