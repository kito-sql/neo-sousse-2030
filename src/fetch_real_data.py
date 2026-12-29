"""Download the real data used by the generator (data/real/*.csv).

- Air quality: hourly PM2.5 from the CAMS atmospheric model, through Open-Meteo (CC BY 4.0).
- Daylight: day or night for each hour, through Open-Meteo.
- Routes between districts: OpenStreetMap roads (ODbL), computed by the OSRM demo server.

The files are kept in Git, so the project also works without an internet connection.
Usage: uv run python -m src.fetch_real_data
"""

import json
import math
import time
from datetime import UTC, datetime
from itertools import permutations
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import pandas as pd

from src.generate_data import DAYS, DISTRICTS, REAL_DIR

AIR_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
WEATHER_URL = "https://api.open-meteo.com/v1/forecast"
ROUTE_URL = "https://router.project-osrm.org/route/v1/driving"
STEPS = 5  # number of points kept on each route


def download(url: str, **params) -> dict | list:
    request = Request(f"{url}?{urlencode(params, safe=',')}",
                      headers={"User-Agent": "student-project/1.0"})
    with urlopen(request, timeout=30) as response:
        return json.load(response)


def hourly(url: str, variable: str) -> pd.DataFrame:
    """The last DAYS days of one variable, for each district."""
    answers = download(
        url, hourly=variable, past_days=DAYS + 1, forecast_days=1, timezone="UTC",
        latitude=",".join(str(d[2]) for d in DISTRICTS),
        longitude=",".join(str(d[3]) for d in DISTRICTS),
    )
    frames = [pd.DataFrame({"district_id": district[0],
                            "ts": pd.to_datetime(answer["hourly"]["time"], utc=True),
                            variable: answer["hourly"][variable]})
              for district, answer in zip(DISTRICTS, answers, strict=True)]
    data = pd.concat(frames)
    data = data[data["ts"] <= datetime.now(UTC)]  # the service also returns a forecast
    return data.groupby("district_id").tail(DAYS * 24)


def points_on_route(line: list[list[float]]) -> str:
    """STEPS points at regular distances on the road, as "lat lon;lat lon;..."."""
    done = [0.0]
    for (lon1, lat1), (lon2, lat2) in zip(line, line[1:], strict=False):
        done.append(done[-1] + math.hypot(lat2 - lat1, (lon2 - lon1) * 0.81))
    points = []
    for step in range(STEPS):
        target = done[-1] * step / (STEPS - 1)
        lon, lat = line[min(range(len(line)), key=lambda i: abs(done[i] - target))]
        points.append(f"{lat:.6f} {lon:.6f}")
    return ";".join(points)


def routes() -> pd.DataFrame:
    rows = []
    for a, b in permutations(DISTRICTS, 2):
        answer = download(f"{ROUTE_URL}/{a[3]},{a[2]};{b[3]},{b[2]}",
                          overview="full", geometries="geojson")
        route = answer["routes"][0]
        rows.append((a[0], b[0], round(route["distance"] / 1000, 2),
                     round(route["duration"] / 60, 1),
                     points_on_route(route["geometry"]["coordinates"])))
        time.sleep(1)  # the demo server accepts one request per second
    return pd.DataFrame(rows, columns=["origin_id", "destination_id", "distance_km",
                                       "duration_min", "points"])


if __name__ == "__main__":
    files = {"air_quality": hourly(AIR_URL, "pm2_5"), "daylight": hourly(WEATHER_URL, "is_day"),
             "routes": routes()}
    REAL_DIR.mkdir(parents=True, exist_ok=True)
    for name, frame in files.items():
        if frame.isna().any().any():
            raise SystemExit(f"{name}: missing values, nothing was saved for this file")
        frame.to_csv(REAL_DIR / f"{name}.csv", index=False, date_format="%Y-%m-%dT%H:%M:%SZ")
        print(f"{name}: {len(frame)} rows")
