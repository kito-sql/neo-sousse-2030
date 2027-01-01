<div align="center">

<img src="docs/assets/logo.svg" alt="Neo-Sousse 2030 logo" width="96" height="96">

# Neo-Sousse 2030

Smart city analytics platform for Sousse combining a normalized PostgreSQL 17 warehouse, transactional ETL, and a Streamlit dashboard over public and simulated urban data.

[![CI](https://github.com/kito-sql/neo-sousse-2030/actions/workflows/ci.yml/badge.svg)](https://github.com/kito-sql/neo-sousse-2030/actions/workflows/ci.yml)
![Python 3.13](https://img.shields.io/badge/Python-3.13-164E63?style=flat-square&logo=python&logoColor=white)
![PostgreSQL 17](https://img.shields.io/badge/PostgreSQL-17-164E63?style=flat-square&logo=postgresql&logoColor=white)
![Streamlit 1.69](https://img.shields.io/badge/Streamlit-1.69-0F766E?style=flat-square&logo=streamlit&logoColor=white)
![Apache ECharts](https://img.shields.io/badge/Apache%20ECharts-6.1-0F766E?style=flat-square)
![Plotly](https://img.shields.io/badge/Plotly-Maps-64748B?style=flat-square&logo=plotly&logoColor=white)
![pytest 16 tests](https://img.shields.io/badge/pytest-16%20tests-166534?style=flat-square&logo=pytest&logoColor=white)
![Ruff](https://img.shields.io/badge/Ruff-lint-4A5A67?style=flat-square&logo=ruff&logoColor=white)

<p>
  <a href="#quick-start"><img src="https://img.shields.io/badge/Quick%20start-164E63?style=for-the-badge" alt="Quick start"></a>
  <a href="#query-performance"><img src="https://img.shields.io/badge/Benchmarks-0F766E?style=for-the-badge" alt="Query benchmarks"></a>
  <a href="#dashboard"><img src="https://img.shields.io/badge/Dashboard-164E63?style=for-the-badge" alt="Dashboard"></a>
  <a href="#architecture-and-pipeline"><img src="https://img.shields.io/badge/Architecture-4A5A67?style=for-the-badge" alt="Architecture"></a>
  <a href="#data-sources"><img src="https://img.shields.io/badge/Data%20sources-B45309?style=for-the-badge" alt="Data sources"></a>
  <a href="#documents-and-status"><img src="https://img.shields.io/badge/Reports-64748B?style=for-the-badge" alt="Reports"></a>
</p>

<br>

<img src="rapport/captures/en/air.png" alt="Neo-Sousse 2030 Air quality tab showing the four key figures, PM2.5 spatial map with sensor sites on a fixed 0 to 35 µg/m³ citywide scale, and hourly heatmap" width="100%">

<sub>ENISo IA2 module project, 2026–2027. Air quality tab with fixed citywide PM2.5 scale (0–35 µg/m³), top-bar URL-bound Filters popover, and SQL query inspection inside every card.</sub>

</div>

## Query performance

A single B-tree index on `sensor_reading(ts)` reduces the latest-24-hour pollution query from **4.160 ms** to **0.161 ms** (**25.8× faster**) across 42,614 readings, keeping every business view below 1 ms.

<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/benchmarks-dark.svg">
    <img src="docs/assets/benchmarks-light.svg" alt="PostgreSQL 17 query latency benchmarks comparing q1 without index at 4.160 ms vs with idx_reading_ts at 0.161 ms, remaining business views under 1 ms, and analytical views at 29.638 ms and 39.504 ms" width="760">
  </picture>
</div>

| View | Purpose | Measured time |
| --- | --- | ---: |
| `q1_polluted_zones` (no index) | Baseline sequential scan without `idx_reading_ts` | 4.160 ms |
| `q1_polluted_zones` | Most polluted districts over the latest 24 hours | **0.161 ms** |
| `q2_sensor_availability` | Active sensor share per district (target 90%) | 0.038 ms |
| `q3_engaged_citizens` | Citizens ranked by engagement score and consultations | 0.130 ms |
| `q4_predictive_savings` | Latest-month savings from AI-approved predictive jobs | 0.111 ms |
| `q5_top_trips` | Autonomous vehicle trips ranked by CO₂ saved | 0.705 ms |
| `a2_sensor_anomalies` | Readings exceeding ±3σ vs same sensor and hour | 29.638 ms |
| `a1_traffic_pollution_lag` | Traffic-to-PM2.5 Pearson correlation across 0–4 h lags | 39.504 ms |

- **Relative time windows:** `q1` and `q4` anchor to `max(ts)` / `max(performed_at)` rather than `now()`, so loaded datasets never go empty as time passes.
- **Minimal indexing:** 15 primary-key indexes (plus 2 unique-constraint indexes on `citizen.email` and `district.name`) handle joins and lookups; only `idx_reading_ts` was added after measurement showed a concrete gain (no TimescaleDB overhead needed at ~43k rows).
- **One transaction, full refresh:** `src.etl` loads all 15 tables with `COPY` inside a single transaction and runs `ANALYZE` before commit.

<details>
<summary><b>How this was measured</b></summary>

- Timings come verbatim from `rapport/source/mesures.json` (also summarized in [TRACKING.md](TRACKING.md)).
- Database: PostgreSQL 17 (`postgres:17-bookworm` in Docker Compose), configured with `timezone=Africa/Tunis`.
- Dataset volume: 48,148 total rows across 15 tables, including 42,614 hourly sensor readings over 60 days (`2026-10-30 19:00` to `2026-12-29 18:00`, Tunis time).
- Method: best of 9 runs per query against the live local Docker container (`q1_noindex` measured without `idx_reading_ts`).
- Caveats: single-machine academic lab benchmark, not a multi-user concurrency load test. `a1_traffic_pollution_lag` compares real CAMS/Open-Meteo PM2.5 against simulated traffic counts, so no causal conclusion should be drawn without real traffic sensors.

</details>

## Dashboard

The Streamlit app (`dashboard.py`) runs as one lean page with six lazy-loaded tabs styled under a locked light **Coastal Civic Console** theme (`.streamlit/config.toml`, `IBM Plex Sans` / `IBM Plex Mono`, `#164E63` marine primary, zero custom CSS hacks).

<table>
  <tr>
    <td width="50%" valign="top">
      <img src="rapport/captures/en/sensors.png" alt="Sensors tab showing availability bar chart with 90 percent target line, stacked status mix by type, and abnormal readings table" width="100%">
      <br><br>
      <b>Sensors and anomalies (<code>q2</code>, <code>a2</code>)</b><br>
      District availability bars against a 90% target line, semantic status counts per sensor type, and a paginated ±3σ anomaly feed with z-scores and textual severity labels (50 of 123 shown).
    </td>
    <td width="50%" valign="top">
      <img src="rapport/captures/en/maintenance.png" alt="Maintenance tab showing mean cost by nature, monthly intervention stack with approved predictive line, summary table, and savings breakdown" width="100%">
      <br><br>
      <b>Maintenance and savings (<code>q4</code>)</b><br>
      Mean cost by nature (curative 1,079 TND vs predictive 274 TND), monthly intervention trend overlaid with AI-approved predictive jobs, and a whole-city savings breakdown (18,723.14 TND across 23/25 approved jobs).
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <img src="rapport/captures/en/citizens.png" alt="Citizens tab showing top 15 disambiguated engagement scores and mobility mode adoption bars" width="100%">
      <br><br>
      <b>Citizens and mobility (<code>q3</code>)</b><br>
      Top 15 engagement scores with automatic ID disambiguation for duplicate names, mobility mode adoption from <code>citizen_mobility</code>, and a searchable top-20 table with progress bars.
    </td>
    <td width="50%" valign="top">
      <img src="rapport/captures/en/vehicles.png" alt="Vehicles tab showing last known fleet positions map without red categories and CO2 saved by propulsion energy" width="100%">
      <br><br>
      <b>Autonomous fleet and CO₂ (<code>q5</code>)</b><br>
      Last known GPS positions of all 12 vehicles (marine Shuttle, teal Sweeper, amber Waste truck), total CO₂ avoided by energy type (579.1 kg across 720 trips), and the top 20 corridors.
    </td>
  </tr>
</table>

- **English and French:** one button switches the whole dashboard (texts, numbers, dates, daily report); `/?lang=fr` opens it in French. In `dashboard.py`, every text is written as `t("English", "Français")`. The `Abbreviations` button explains each short form.
- **Live replay:** the last tab plays back the stored hourly readings of all 30 sensors, 3 hours every 3 seconds (adjustable: 1, 3 or 6 hours; 3, 5 or 10 seconds), with alerts in red. It is a replay, not physical sensors, and it never writes to the database.
- **URL-bound filtering without dead ends:** the top-bar `Filters` popover uses `st.pills(..., bind="query-params")`; clearing all districts safely displays the entire city instead of halting on an empty state, and deep links like `/?districts=Akouda&aq_days=14d` preserve both filter counts and scoped history windows.
- **Inspectable SQL in every card:** every chart, map, and table lives inside an `st.card` with a compact `SQL` popover in `header_extras` showing the exact query or view behind the panel.
- **Scientifically honest scales:** the PM2.5 density map locks `range_color` citywide (`0` to `max(35, global_max) µg/m³`) *before* district filtering so cleaner districts like Akouda stay pale sand rather than rescaling to crimson. Sensor-site dots keep locations legible at low CAMS concentrations.
- **Lazy execution and built-in data audit:** hidden tabs stay dormant via `on_change="rerun"` gated on `.open`, every visual and table includes a descriptive `alt=` label, and a collapsed **Data quality and daily report** expander surfaces live row counts across all 15 tables, ETL rejection stats, and a download button for the latest daily Markdown report.

## Architecture and pipeline

![Neo-Sousse 2030 architecture showing real sources, data preparation, pandas and psycopg ETL with rejects CSV, Docker Compose PostgreSQL 17 with 15 tables and 7 SQL views, Streamlit dashboard, and daily Markdown report](rapport/graphiques/01_architecture_en.png)

| Component | Path | Responsibility |
| --- | --- | --- |
| Public data fetcher | `src/fetch_real_data.py` | Downloads 60-day PM2.5 and daylight from Open-Meteo and inter-district driving routes from OSRM into `data/real/` |
| Dataset builder | `src/generate_data.py` | Combines real files with simulated sensors, maintenance, citizens, and fleet records, plus 43 intentional dirty rows |
| Transactional ETL | `src/etl.py` | Deduplicates, validates FKs/ranges/dual-technician rules, normalizes emails, writes `data/rejects.csv`, and loads PostgreSQL via `COPY` |
| Schema & views | `sql/01_tables.sql`, `sql/02_views.sql` | 15 BCNF tables, `CHECK` constraints, deferred dual-technician trigger, `idx_reading_ts`, and 7 analytical views |
| Dashboard | `dashboard.py`, `.streamlit/config.toml` | 1-page, 5-tab interactive console with Apache ECharts, Plotly MapLibre maps, and cached PostgreSQL queries |
| Periodic reporter | `src/daily_report.py` | Writes daily PM2.5 summary Markdown reports to `data/reports/`; supports `--schedule` (07:00 daily loop) |

<details>
<summary><b>Database schema (15 BCNF tables) and integrity rules</b></summary>

Current row counts from the loaded dataset (48,148 rows total):

| Domain | Tables and row counts |
| --- | --- |
| Geography & owners | `district` (6), `owner` (3) |
| Sensors & readings | `sensor_type` (5), `sensor` (30), `sensor_reading` (42,614) |
| Maintenance | `technician` (10), `intervention` (180), `intervention_technician` (360) |
| Citizens | `citizen` (100), `citizen_mobility` (208), `consultation` (8), `participation` (292) |
| Autonomous fleet | `vehicle` (12), `vehicle_position` (3,600), `trip` (720) |

Key constraints enforced inside PostgreSQL (`sql/01_tables.sql`):
- **Non-negative readings and valid domains:** `CHECK` constraints on `value >= 0`, `duration_min > 0`, `cost_tnd >= 0`, `co2_reduction_kg >= 0`, `engagement_score BETWEEN 0 AND 100`, `ai_confidence BETWEEN 0 AND 1`, `origin_id <> destination_id`, and enumerated status/type/energy/mode values.
- **Dual-technician rule:** a `DEFERRABLE INITIALLY DEFERRED` constraint trigger (`check_two_technicians`) requires every intervention to have both a `performer` and a `validator` at commit time, while `PRIMARY KEY (intervention_id, technician_id)` prevents one technician from holding both roles.
- **AI-approved savings only:** `q4_predictive_savings` counts savings solely when `ai_verdict = 'approved'`, defined as mean curative cost for the same sensor type minus actual predictive cost.

</details>

<details>
<summary><b>ETL cleaning and intentional rejected rows (43)</b></summary>

`src/generate_data.py` injects 43 dirty records so `src.etl` demonstrates real validation rather than passing silently. On a standard run, `data/rejects.csv` logs:

| Table | Reason | Rejected rows |
| --- | --- | ---: |
| `sensor_reading` | `duplicate` | 20 |
| `sensor_reading` | `missing value` | 10 |
| `sensor_reading` | `negative value` | 10 |
| `sensor_reading` | `unknown sensor` | 1 |
| `intervention` | `needs a performer and a validator` | 1 |
| `intervention_technician` | `needs a performer and a validator` | 1 |

Citizen emails are also trimmed and lowercased (`strip().lower()`). Running `uv run python -m src.etl` twice produces identical database state (verified by `test_etl_can_be_run_twice`).

</details>

## Privacy

- **No real personal data:** all 100 citizens, 10 technicians, and 3 owners are fictional records generated by `src/generate_data.py`; showing citizen names in `q3` is strictly for demonstrating the specification query.
- **Local secrets and outputs stay gitignored:** `.env`, `data/source/`, `data/rejects.csv`, `data/reports/`, and Docker volume data are excluded by `.gitignore`. Only public non-personal datasets under `data/real/` are versioned.
- **External requests:** outbound network access happens only when explicitly running `src.fetch_real_data` (Open-Meteo and OSRM), when browsers load Carto Positron map tiles, or when Streamlit loads `IBM Plex Sans` / `IBM Plex Mono` from Google Fonts.
- **Local academic scope:** PostgreSQL binds to `127.0.0.1` (`docker-compose.yml`), Streamlit runs on `127.0.0.1` with `gatherUsageStats = false` and `toolbarMode = "minimal"`, and no user login layer is included because the app is designed for local classroom demonstration.

## Quick start

Install [Docker Desktop](https://www.docker.com/products/docker-desktop/) and [uv](https://docs.astral.sh/uv/) first, then run these commands in **PowerShell** from the repository root:

```powershell
# 1. Create local environment config (skip if .env already exists) and set POSTGRES_PASSWORD
Copy-Item .env.example .env

# 2. Start PostgreSQL 17 (creates tables and views on first launch)
docker compose up -d --wait

# 3. Install Python dependencies from uv.lock
uv sync

# 4. Combine data/real/ public files with simulated city records (writes 15 CSVs to data/source/)
uv run python -m src.generate_data

# 5. Clean and load everything in one transaction (expect 43 rejected rows in data/rejects.csv)
uv run python -m src.etl

# 6. Launch the dashboard at http://localhost:8501
uv run streamlit run dashboard.py
```

On later runs, data persists in the Docker volume, so two commands are enough:

```powershell
docker compose up -d --wait
uv run streamlit run dashboard.py
```

<details>
<summary><b>Environment variables, CLI commands, and troubleshooting</b></summary>

Default environment variables from `.env.example`:

| Variable | Default | Notes |
| --- | --- | --- |
| `POSTGRES_HOST` | `127.0.0.1` | Hostname used by `src/db.py` |
| `POSTGRES_PORT` | `5433` | Host port mapped to container `5432` |
| `POSTGRES_DB` | `neosousse` | Database name |
| `POSTGRES_USER` | `postgres` | Database user |
| `POSTGRES_PASSWORD` | `change_me` | Required; replace before first `docker compose up` |

Additional commands:

| Command | Purpose |
| --- | --- |
| `uv run python -m src.fetch_real_data` | Refresh `data/real/*.csv` from Open-Meteo and OSRM (~1 min, internet needed); then rerun `generate_data` and `etl` (changes numbers relative to the written PDFs) |
| `uv run python -m src.daily_report` | Write the air quality report of the latest complete day to `data/reports/`, in English and in French |
| `uv run python -m src.daily_report --schedule` | Repeat daily at `07:00` while the terminal process stays running |
| `uv run pytest` | Run 16 tests against the live database (mutations roll back automatically) |
| `uv run ruff check .` | Run Ruff linting (`E`, `F`, `I`, `UP`, `B`, line length 100) |
| `uv run --with typst python rapport/source/build.py` | Rebuild both PDFs (`Rapport_Neo-Sousse_2030.pdf`, `Presentation_Guide_EN.pdf`) |
| `uv run --with playwright python rapport/source/figures.py` | Regenerate the 20 PNG figures in `rapport/graphiques/` (uses Microsoft Edge + internet) |
| `docker compose stop` | Stop PostgreSQL while keeping loaded data |
| `docker compose down -v` | Delete the database volume (required after editing `sql/`, then rerun steps 2, 4, and 5) |

Troubleshooting:

| Symptom | Fix |
| --- | --- |
| `failed to connect to the docker API` | Start Docker Desktop and wait until it reports healthy |
| `port is already allocated` | Change `POSTGRES_PORT` in `.env`, then rerun `docker compose up -d --wait` |
| `password authentication failed` | PostgreSQL locks the password on initial volume creation; restore the original password or reset with `docker compose down -v` |
| `Database is empty` in the dashboard | Run `src.generate_data` and `src.etl` |
| `relation "..." does not exist` | Volume predates current `sql/` files; reset with `docker compose down -v` and reload |

</details>

## Data sources

The project has no physical street sensors. Public inputs are documented with dates and licences in [data/real/SOURCES.md](data/real/SOURCES.md) (consulted 29 December 2026):

| Input | Source | Licence |
| --- | --- | --- |
| Hourly PM2.5 (60 days) | CAMS atmospheric model (Copernicus) via [Open-Meteo Air Quality API](https://open-meteo.com/en/docs/air-quality-api) | CC BY 4.0 |
| Daylight flag (`is_day`) | [Open-Meteo Weather Forecast API](https://open-meteo.com/en/docs) | CC BY 4.0 |
| District centres & routes | © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors; routes via [OSRM](https://project-osrm.org) | ODbL |
| Tunisia grid carbon intensity (2025) | Ember (2026) via [Our World in Data](https://ourworldindata.org/grapher/carbon-intensity-electricity) | CC BY 4.0 |
| Petrol, hybrid & electric car factors | [UK DESNZ GHG conversion factors 2026](https://www.gov.uk/government/publications/greenhouse-gas-reporting-conversion-factors-2026) | OGL v3.0 |
| Hydrogen emissions & consumption | [IEA Global Hydrogen Review 2024](https://www.iea.org/reports/global-hydrogen-review-2024/ghg-emissions-of-hydrogen-and-its-derivatives) & [Toyota Mirai specs (2023)](https://media.toyota.co.uk/wp-content/uploads/sites/5/pdf/230123M-Mirai-Tech-Spec.pdf) | CC BY 4.0 / cited |
| PM2.5 24 h guideline (15 µg/m³) | [WHO Global air quality guidelines (2021)](https://www.who.int/publications/i/item/9789240034228) | Value cited |

<details>
<summary><b>Modelling caveats and simulated columns</b></summary>

- **CAMS grid resolution:** the model provides roughly one point every 11 km, so two pairs of nearby districts (`Sousse Medina` / `Sousse Jawhara` and `Sousse Riadh` / `Hammam Sousse`) receive identical PM2.5 series. Values are atmospheric model estimates, not street-level station readings.
- **Simulated domains:** traffic counts, energy consumption, waste fill levels, lighting lux, sensor statuses, technicians, maintenance interventions/costs, citizens, consultations, vehicle telemetry, and trips are generated by `src/generate_data.py`.
- **Assumed baselines:** intervention costs and the curative-average savings definition are project assumptions; CO₂ factors represent average passenger cars.

</details>

## Documents and status

| Path | Description |
| --- | --- |
| `__PM 26-27_.pdf` | Original ENISo project specification |
| [rapport/Rapport_Neo-Sousse_2030.pdf](rapport/Rapport_Neo-Sousse_2030.pdf) | Full project report in French (35 pages, Typst) |
| [rapport/Presentation_Guide_EN.pdf](rapport/Presentation_Guide_EN.pdf) | English summary, demo plan, and Q&A (12 pages, Typst) |
| [rapport/graphiques/](rapport/graphiques/) | 20 generated diagrams, maps, and charts (PNG) |
| [docs/rapport_theorique.md](docs/rapport_theorique.md) | Theory notes covering tasks 1–8 (French) |
| [TRACKING.md](TRACKING.md) | Task checklist, benchmark notes, removed scope, and open items |
| `sql/` | `01_tables.sql` (schema, trigger, index) and `02_views.sql` (`q1`–`q5`, `a1`, `a2`) |
| `src/` | `db.py`, `fetch_real_data.py`, `generate_data.py`, `etl.py`, `daily_report.py` |
| `tests/` | 16 pytest checks: data loading, trigger rules and views (rolled back), and the dashboard (both languages, replay) |

**Known open items** (tracked in [TRACKING.md](TRACKING.md)):
- Author and supervisor placeholders in the Typst report remain to be filled in before submission.
- The predictive-savings formula (mean curative cost for the same sensor type minus actual cost) is a documented assumption to confirm with the supervisor.
- Map basemap tiles and Google Fonts require an internet connection; offline runs keep data, dots, and fallback fonts usable.
- `python -m src.daily_report --schedule` runs in the foreground only, which suffices for live demonstrations.
