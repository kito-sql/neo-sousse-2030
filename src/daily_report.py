"""Task 11b: daily air quality report, in English and in French
(data/reports/air_quality_<date>.md and qualite_air_<date>.md).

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


TEXTS = {
    "en": {
        "file": "air_quality",
        "title": "Air quality report",
        "columns": "District | Mean fine particles, PM2.5 (µg/m³) | Highest (µg/m³) | "
                   "Hours measured | World Health Organization limit (15 µg/m³)",
        "over": "exceeded", "ok": "respected",
        "abnormal": "Abnormal readings:",
        "source": "Source: Copernicus Atmosphere Monitoring Service, through Open-Meteo.com, "
                  "Creative Commons Attribution 4.0 licence. Values from a model, not from "
                  "street sensors. µg/m³: microgram per cubic metre of air.",
    },
    "fr": {
        "file": "qualite_air",
        "title": "Rapport sur la qualité de l'air",
        "columns": "Arrondissement | Moyenne des particules fines, PM2.5 (µg/m³) | "
                   "Maximum (µg/m³) | Heures mesurées | "
                   "Limite de l'Organisation mondiale de la santé (15 µg/m³)",
        "over": "dépassée", "ok": "respectée",
        "abnormal": "Mesures anormales :",
        "source": "Source : Copernicus Atmosphere Monitoring Service, via Open-Meteo.com, "
                  "licence Creative Commons Attribution 4.0. Valeurs d'un modèle, et non de "
                  "capteurs de rue. µg/m³ : microgramme par mètre cube d'air.",
    },
}


def build_reports(day: date | None = None) -> list[Path]:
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

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    paths = []
    for lang, text in TEXTS.items():
        shown_day = f"{day:%d/%m/%Y}" if lang == "fr" else day
        lines = [f"# {text['title']} - {shown_day}", "",
                 f"| {text['columns']} |", "| --- | --- | --- | --- | --- |"]
        for z in zones.itertuples():
            mean, peak = str(z.mean), str(z.peak)
            if lang == "fr":
                mean, peak = mean.replace(".", ","), peak.replace(".", ",")
            result = text["over"] if z.mean > WHO_LIMIT else text["ok"]
            lines.append(f"| {z.name} | {mean} | {peak} | {z.readings} | {result} |")
        lines += ["", f"{text['abnormal']} {anomalies}", "", text["source"], ""]
        path = REPORTS_DIR / f"{text['file']}_{day}.md"
        path.write_text("\n".join(lines), encoding="utf-8")
        paths.append(path)
    return paths


if __name__ == "__main__":
    if "--schedule" in sys.argv:
        while True:
            now = datetime.now()
            run_at = now.replace(hour=7, minute=0, second=0, microsecond=0)
            if run_at <= now:
                run_at += timedelta(days=1)
            print(f"Next report: {run_at}", flush=True)
            time.sleep((run_at - now).total_seconds())
            print(*build_reports(), sep="\n", flush=True)
    print(*build_reports(), sep="\n")
