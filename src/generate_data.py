"""Task 9b: build the source files (data/source/*.csv).

Real data (data/real, see src.fetch_real_data): PM2.5, daylight, district positions, distance,
duration and path of the routes. The CO2 factors are published figures. Everything else is
simulated: the city has no public data on its sensors, maintenance, citizens or vehicles.

A few dirty rows are added on purpose so that the ETL has something to clean.
Usage: uv run python -m src.generate_data
"""

import math
import random
import uuid
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd

SOURCE_DIR = Path("data/source")
REAL_DIR = Path("data/real")
DAYS = 60

# Centre of each delegation in OpenStreetMap, then the simulated traffic factor.
DISTRICTS = [  # id, name, latitude, longitude, traffic factor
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
# Emissions in g CO2e/km for an average car, from the energy source to the wheel.
# The thermal (petrol) car is the comparison baseline. Sources:
# [1] UK government greenhouse gas conversion factors 2026: driving + fuel production
# [2] Ember, through Our World in Data: electricity in Tunisia in 2025, g CO2e/kWh
# [3] IEA, Global Hydrogen Review 2024: 10 to 12 kg CO2e per kg of hydrogen from natural gas
# [4] Toyota Mirai: 0.79 to 0.89 kg of hydrogen per 100 km (WLTP), middle value
CO2_G_KM = {
    "thermal": 161.52 + 45.99,  # [1]
    "hybrid": 129.61 + 33.15,  # [1]
    "electric": 0.20358 * 560.29,  # kWh/km [1] x electricity [2]
    "hydrogen": 0.0084 * 11_000,  # kg/km [4] x hydrogen [3]
}
COST_RANGE = {"predictive": (150, 400), "corrective": (300, 700), "curative": (700, 1500)}


def traffic_level(ts: datetime) -> float:
    """Traffic between 0 and 1 with a morning and an evening peak (Tunis = UTC+1)."""
    hour = (ts.hour + 1) % 24
    return 0.1 + 0.9 * max(math.exp(-((hour - 8) ** 2) / 6), math.exp(-((hour - 18) ** 2) / 8))


def simulated_value(rng: random.Random, kind: str, ts: datetime, factor: float,
                    is_day: int) -> float:
    hour = (ts.hour + 1) % 24
    if kind == "traffic":
        return factor * 900 * traffic_level(ts) * rng.uniform(0.85, 1.15)
    if kind == "energy":
        return (40 + 60 * traffic_level(ts)) * rng.uniform(0.9, 1.1)
    if kind == "waste":  # filled during the day, emptied at 05:00
        return min(100, 4 * ((hour - 5) % 24) * rng.uniform(0.8, 1.1))
    return (2 if is_day else 30) * rng.uniform(0.9, 1.1)  # street lights on after sunset


def read_real(name: str, column: str) -> dict[tuple[int, datetime], float]:
    frame = pd.read_csv(REAL_DIR / f"{name}.csv", parse_dates=["ts"])
    return {(d, ts.to_pydatetime()): value
            for d, ts, value in zip(frame["district_id"], frame["ts"], frame[column], strict=True)}


def generate(seed: int = 2026) -> dict[str, pd.DataFrame]:
    rng = random.Random(seed)
    pm25, daylight = read_real("air_quality", "pm2_5"), read_real("daylight", "is_day")
    routes = {(r.origin_id, r.destination_id): r
              for r in pd.read_csv(REAL_DIR / "routes.csv").itertuples()}
    end = min(max(ts for _, ts in pm25), max(ts for _, ts in daylight))  # latest real hour

    def person() -> str:
        return f"{rng.choice(FIRST)} {rng.choice(LAST)}"

    sensors, readings = [], []
    for d_id, _, lat, lon, factor in DISTRICTS:
        for kind, _, _ in SENSOR_TYPES:
            sensor_id = str(uuid.UUID(int=rng.getrandbits(128), version=4))
            status = rng.choices(["active", "maintenance", "out_of_service"], [80, 12, 8])[0]
            if kind == "air_quality":
                status = "active"  # one virtual station per district, always available
            installed = (end - timedelta(days=rng.randint(100, 900))).date()
            # The air station is at the exact point used to download its data.
            shift = 0 if kind == "air_quality" else 0.008
            sensors.append((sensor_id, kind, rng.randint(1, 3), d_id,
                            round(lat + rng.uniform(-shift, shift), 6),
                            round(lon + rng.uniform(-shift, shift), 6), status, installed))
            # A sensor that is not active stopped measuring a few days ago.
            silent_hours = 0 if status == "active" else rng.randint(24, 120)
            for h in range(silent_hours, DAYS * 24):
                ts = end - timedelta(hours=h)
                if (d_id, ts) not in pm25 or (d_id, ts) not in daylight:
                    continue
                if kind == "air_quality":
                    value = pm25[d_id, ts]  # real value, never modified
                else:
                    value = simulated_value(rng, kind, ts, factor, daylight[d_id, ts])
                    if rng.random() < 0.0005:
                        value *= 4  # simulated fault, to be found by a2_sensor_anomalies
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
    parking = random.Random(seed + 1)
    for plate, _, energy in vehicles:
        for day in range(30):
            for slot in range(2):  # two trips a day, 12 h apart, so they never overlap
                start = end - timedelta(days=day, hours=12 * slot + 2, minutes=rng.randint(0, 59))
                route = routes[tuple(rng.sample([d[0] for d in DISTRICTS], 2))]
                saved = route.distance_km * (CO2_G_KM["thermal"] - CO2_G_KM[energy]) / 1000
                trips.append((plate, start.isoformat(), route.origin_id, route.destination_id,
                              round(route.duration_min), round(saved, 3)))
                points = [point.split() for point in route.points.split(";")]
                for step, (lat, lon) in enumerate(points):
                    ts = start + timedelta(minutes=route.duration_min * step / (len(points) - 1))
                    # A trip starts and ends at an address near the centre of the district.
                    shift = 0.006 if step in (0, len(points) - 1) else 0
                    positions.append((plate, ts.isoformat(),
                                      round(float(lat) + parking.uniform(-shift, shift), 6),
                                      round(float(lon) + parking.uniform(-shift, shift), 6)))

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
