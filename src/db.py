"""Database connection shared by the ETL, the report, the dashboard and the tests."""

import os

import pandas as pd
import psycopg
from dotenv import load_dotenv

load_dotenv()


def connect() -> psycopg.Connection:
    return psycopg.connect(
        host=os.getenv("POSTGRES_HOST", "127.0.0.1"),
        port=os.getenv("POSTGRES_PORT", "5433"),
        dbname=os.getenv("POSTGRES_DB", "neosousse"),
        user=os.getenv("POSTGRES_USER", "postgres"),
        password=os.environ["POSTGRES_PASSWORD"],
    )


def query(sql: str, params: tuple | None = None) -> pd.DataFrame:
    with connect() as conn:
        cur = conn.execute(sql, params)
        return pd.DataFrame(cur.fetchall(), columns=[c.name for c in cur.description])
