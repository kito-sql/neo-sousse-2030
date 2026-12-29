"""Task 9b: generate the synthetic source files (data/source/*.csv).

A few dirty rows are added on purpose so that the ETL has something to clean.
Usage: uv run python -m src.generate_data
"""

import math
import random
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pandas as pd

SOURCE_DIR = Path("data/source")
DAYS = 60

DISTRICTS = [  # id, name, latitude, longitude, pollution factor
    (1, "Sousse Medina", 35.8362, 10.6324, 1.3),
    (2, "Sousse Jawhara", 35.8279, 10.6121, 1.1),
    (3, "Sousse Riadh", 35.8046, 10.5960, 1.0),
    (4, "Sidi Abdelhamid", 35.7964, 10.6575, 1.5),
    (5, "Hammam Sousse", 35.8750, 10.5935, 0.8),
    (6, "Akouda", 35.9052, 10.5621, 0.7),
]
OWNERS = [
    (1, "municipality", "Municipalite de Neo-Sousse", "Avenue Habib Bourguiba, Sousse",
     "+216 73 000 001", "capteurs@neosousse.example"),
    (2, "private", "GreenSense", "Technopole de Sousse", "+216 73 000 002",
     "contact@greensense.example"),
    (3, "private", "UrbanFlow", "Zone industrielle Sidi Abdelhamid", "+216 73 000 003",
     "contact@urbanflow.example"),
]
SENSOR_TYPES = [
    ("air_quality", "PM2.5 concentration", "ug/m3"),
    ("traffic", "Vehicle flow", "veh/h"),
    ("energy", "Consumption", "kWh"),
    ("waste", "Bin fill level", "%"),
    ("lighting", "Illuminance", "lux"),
]
CERTIFICATIONS = ["Electrical systems", "IoT networks", "Air quality metrology"]
CONSULTATIONS = [
    "Plan velo", "Zones a faibles emissions", "Tri des dechets", "Eclairage public",
    "Budget participatif", "Transport public", "Espaces verts", "Energie solaire",
]
FIRST = ["Amine", "Ines", "Youssef", "Mariem", "Khalil", "Salma", "Omar", "Nour", "Rami", "Sarra"]
LAST = ["Trabelsi", "Gharbi", "Jaziri", "Mansour", "Ayari", "Bouzid", "Chebbi", "Haddad"]
MODES = ["walking", "cycling", "public_transport", "carpooling", "car"]
# Assumed emissions in g CO2/km; the thermal vehicle is the comparison baseline.
CO2_G_KM = {"thermal": 180, "hybrid": 110, "electric": 60, "hydrogen": 40}
COST_RANGE = {"predictive": (150, 400), "corrective": (300, 700), "curative": (700, 1500)}


def traffic_level(ts: datetime) -> float:
    """Traffic between 0 and 1 with a morning and an evening peak (Tunis = UTC+1)."""
    hour = (ts.hour + 1) % 24
    return 0.1 + 0.9 * max(math.exp(-((hour - 8) ** 2) / 6), math.exp(-((hour - 18) ** 2) / 8))


def reading_value(rng: random.Random, kind: str, ts: datetime, factor: float) -> float:
    hour = (ts.hour + 1) % 24
    if kind == "air_quality":  # follows the traffic of the previous hour
        return factor * (8 + 25 * traffic_level(ts - timedelta(hours=1))) * rng.uniform(0.8, 1.2)
    if kind == "traffic":
        return factor * 900 * traffic_level(ts) * rng.uniform(0.85, 1.15)
    if kind == "energy":
        return (40 + 60 * traffic_level(ts)) * rng.uniform(0.9, 1.1)
    if kind == "waste":  # filled during the day, emptied at 05:00
        return min(100, 4 * ((hour - 5) % 24) * rng.uniform(0.8, 1.1))
    return (30 if hour >= 18 or hour < 6 else 2) * rng.uniform(0.9, 1.1)


def generate(seed: int = 2026, end: datetime | None = None) -> dict[str, pd.DataFrame]:
    rng = random.Random(seed)
    end = (end or datetime.now(UTC)).replace(minute=0, second=0, microsecond=0)
    district = {d[0]: d for d in DISTRICTS}

    def person() -> str:
        return f"{rng.choice(FIRST)} {rng.choice(LAST)}"

    sensors, readings = [], []
    for d_id, _, lat, lon, factor in DISTRICTS:
        kinds = ("air_quality", "air_quality", "traffic", "energy", "waste", "lighting")
        for n, kind in enumerate(kinds):
            sensor_id = str(uuid.UUID(int=rng.getrandbits(128), version=4))
            status = rng.choices(["active", "maintenance", "out_of_service"], [80, 12, 8])[0]
            if n == 0:
                status = "active"  # every district keeps at least one working air sensor
            installed = (end - timedelta(days=rng.randint(100, 900))).date()
            sensors.append((sensor_id, kind, rng.randint(1, 3), d_id,
                            round(lat + rng.uniform(-0.008, 0.008), 6),
                            round(lon + rng.uniform(-0.008, 0.008), 6), status, installed))
            # A sensor that is not active stopped measuring a few days ago.
            silent_hours = 0 if status == "active" else rng.randint(24, 120)
            for h in range(silent_hours, DAYS * 24):
                ts = end - timedelta(hours=h)
                value = reading_value(rng, kind, ts, factor)
                if rng.random() < 0.0005:
                    value *= 4  # real anomaly, to be found by the view a2_sensor_anomalies
                readings.append((sensor_id, ts.isoformat(), round(value, 2)))

    technicians = [(i, person(), rng.choice(CERTIFICATIONS)) for i in range(1, 11)]
    interventions, assignments = [], []
    for i in range(1, 181):
        nature = rng.choices(["predictive", "corrective", "curative"], [45, 30, 25])[0]
        interventions.append((
            i, rng.choice(sensors)[0],
            (end - timedelta(minutes=rng.randint(0, 90 * 24 * 60))).isoformat(), nature,
            rng.randint(20, 240), round(rng.uniform(*COST_RANGE[nature]), 2),
            round(rng.uniform(1, 25), 2),
            rng.choices(["approved", "rejected"], [90, 10])[0], round(rng.uniform(0.6, 0.99), 2),
        ))
        performer, validator = rng.sample(range(1, 11), 2)
        assignments += [(i, performer, "performer"), (i, validator, "validator")]

    citizens, mobility, participations = [], [], []
    for i in range(1, 101):
        name = person()
        attended = rng.sample(range(1, len(CONSULTATIONS) + 1), rng.randint(0, 6))
        citizens.append((i, name, f"{rng.randint(1, 120)} rue {rng.randint(1, 60)}, Sousse",
                         f"+216 20 {i:03d} 000", f"{name.replace(' ', '.')}{i}@mail.example",
                         round(min(100, rng.uniform(10, 70) + 5 * len(attended)), 1)))
        mobility += [(i, m) for m in rng.sample(MODES, rng.randint(1, 3))]
        participations += [(i, c) for c in attended]
    consultations = [(i, title, (end - timedelta(days=30 * i)).date())
                     for i, title in enumerate(CONSULTATIONS, 1)]

    vehicles = [(f"{200 + i} TU {1000 + 37 * i}", rng.choice(["shuttle", "waste_truck", "sweeper"]),
                 rng.choice(["electric", "electric", "hybrid", "hydrogen"])) for i in range(12)]
    trips, positions = [], []
    for plate, _, energy in vehicles:
        for day in range(30):
            for slot in range(2):  # two trips a day, 12 h apart, so they never overlap
                start = end - timedelta(days=day, hours=12 * slot + 2, minutes=rng.randint(0, 59))
                origin, dest = (district[k] for k in rng.sample(sorted(district), 2))
                km = 111 * math.hypot(origin[2] - dest[2], (origin[3] - dest[3]) * 0.81)
                km *= rng.uniform(1.2, 1.6)  # roads are longer than a straight line
                minutes = max(5, round(km / 25 * 60))
                saved = km * (CO2_G_KM["thermal"] - CO2_G_KM[energy]) / 1000
                trips.append((plate, start.isoformat(), origin[0], dest[0], minutes,
                              round(saved, 3)))
                for step in range(5):
                    f = step / 4  # straight line plus a small GPS error
                    lat = origin[2] + f * (dest[2] - origin[2]) + rng.uniform(-0.006, 0.006)
                    lon = origin[3] + f * (dest[3] - origin[3]) + rng.uniform(-0.006, 0.006)
                    positions.append((plate, (start + timedelta(minutes=minutes * f)).isoformat(),
                                      round(lat, 6), round(lon, 6)))

    # Dirty rows: negative and missing values, unknown sensor, duplicates, one technician only.
    for s in sensors[:10]:
        readings.append((s[0], (end - timedelta(hours=1, minutes=30)).isoformat(), -5.0))
        readings.append((s[0], (end - timedelta(hours=2, minutes=30)).isoformat(), None))
    readings.append((str(uuid.UUID(int=0)), end.isoformat(), 12.0))
    readings += readings[:20]
    interventions.append((181, sensors[0][0], end.isoformat(), "corrective", 30, 350, 2,
                          "approved", 0.9))
    assignments.append((181, 1, "performer"))

    return {
        "district": pd.DataFrame([d[:4] for d in DISTRICTS],
                                 columns=["district_id", "name", "latitude", "longitude"]),
        "owner": pd.DataFrame(OWNERS, columns=["owner_id", "owner_type", "name", "address",
                                               "phone", "email"]),
        "sensor_type": pd.DataFrame(SENSOR_TYPES, columns=["type_code", "measure", "unit"]),
        "sensor": pd.DataFrame(sensors, columns=["sensor_id", "type_code", "owner_id",
                                                 "district_id", "latitude", "longitude", "status",
                                                 "installed_on"]),
        "sensor_reading": pd.DataFrame(readings, columns=["sensor_id", "ts", "value"]),
        "technician": pd.DataFrame(technicians, columns=["technician_id", "name", "certification"]),
        "intervention": pd.DataFrame(interventions, columns=[
            "intervention_id", "sensor_id", "performed_at", "nature", "duration_min", "cost_tnd",
            "co2_reduction_kg", "ai_verdict", "ai_confidence"]),
        "intervention_technician": pd.DataFrame(
            assignments, columns=["intervention_id", "technician_id", "role"]),
        "citizen": pd.DataFrame(citizens, columns=["citizen_id", "name", "address", "phone",
                                                   "email", "engagement_score"]),
        "citizen_mobility": pd.DataFrame(mobility, columns=["citizen_id", "mode"]),
        "consultation": pd.DataFrame(consultations,
                                     columns=["consultation_id", "title", "held_on"]),
        "participation": pd.DataFrame(participations, columns=["citizen_id", "consultation_id"]),
        "vehicle": pd.DataFrame(vehicles, columns=["license_plate", "vehicle_type", "energy"]),
        "vehicle_position": pd.DataFrame(positions, columns=["license_plate", "ts", "latitude",
                                                             "longitude"]),
        "trip": pd.DataFrame(trips, columns=["license_plate", "started_at", "origin_id",
                                             "destination_id", "duration_min", "co2_saved_kg"]),
    }


if __name__ == "__main__":
    SOURCE_DIR.mkdir(parents=True, exist_ok=True)
    for name, frame in generate().items():
        frame.to_csv(SOURCE_DIR / f"{name}.csv", index=False)
        print(f"{name}: {len(frame)} rows")
