"""Task 11b: daily air quality report (data/reports/air_quality_<date>.md).

Usage: uv run python -m src.daily_report              last complete day
       uv run python -m src.daily_report --schedule   every day at 07:00
"""

import sys
import time
from datetime import date, datetime, timedelta
from pathlib import Path

from src.db import query

REPORTS_DIR = Path("data/reports")
WHO_LIMIT = 15  # WHO 2021 guideline for the 24-hour mean of PM2.5, in ug/m3


def build_report(day: date | None = None) -> Path:
    day = day or query("SELECT max(ts)::date - 1 AS day FROM sensor_reading")["day"][0]
    zones = query(
        """
        SELECT d.name, round(avg(r.value)::numeric, 1) AS mean,
               round(max(r.value)::numeric, 1) AS peak, count(*) AS readings
        FROM sensor_reading r JOIN sensor s USING (sensor_id) JOIN district d USING (district_id)
        WHERE s.type_code = 'air_quality' AND r.ts >= %s::date AND r.ts < %s::date + 1
        GROUP BY d.name ORDER BY mean DESC
        """,
        (day, day),
    )
    anomalies = query(
        "SELECT count(*) AS n FROM a2_sensor_anomalies "
        "WHERE type_code = 'air_quality' AND ts::date = %s",
        (day,),
    )["n"][0]

    lines = [f"# Air quality report - {day}", "",
             "| District | Mean PM2.5 (ug/m3) | Peak | Readings | WHO limit (15) |",
             "| --- | --- | --- | --- | --- |"]
    for z in zones.itertuples():
        lines.append(f"| {z.name} | {z.mean} | {z.peak} | {z.readings} | "
                     f"{'exceeded' if z.mean > WHO_LIMIT else 'ok'} |")
    lines += ["", f"Abnormal readings: {anomalies}", "",
              "Source: CAMS atmospheric model (Copernicus), through Open-Meteo.com, CC BY 4.0. "
              "Modelled values, not street sensors.", ""]

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    path = REPORTS_DIR / f"air_quality_{day}.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


if __name__ == "__main__":
    if "--schedule" in sys.argv:
        while True:
            now = datetime.now()
            run_at = now.replace(hour=7, minute=0, second=0, microsecond=0)
            if run_at <= now:
                run_at += timedelta(days=1)
            print(f"Next report: {run_at}", flush=True)
            time.sleep((run_at - now).total_seconds())
            print(build_report(), flush=True)
    print(build_report())
