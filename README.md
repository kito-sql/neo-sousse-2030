# Neo-Sousse 2030: Smart City Analytics Platform

ENISo IA2 module project, 2026-2027. The platform generates, cleans, stores and displays city data: sensors, maintenance, citizens and autonomous vehicles. All data is synthetic.

**Stack:** PostgreSQL 17 (Docker), Python 3.13, pandas, psycopg, Streamlit, Plotly, pytest, Ruff.

| Document | Content |
| --- | --- |
| `__PM 26-27_.pdf` | Specification |
| [rapport/Rapport_Neo-Sousse_2030.pdf](rapport/Rapport_Neo-Sousse_2030.pdf) | Full project report (French) |
| [rapport/graphiques/](rapport/graphiques/) | Every diagram and chart as a PNG |
| [docs/rapport_theorique.md](docs/rapport_theorique.md) | Theory, tasks 1-8 (French) |
| [TRACKING.md](TRACKING.md) | Progress, audit and issues |

## Execution steps

Install [Docker Desktop](https://www.docker.com/products/docker-desktop/) and [uv](https://docs.astral.sh/uv/) first. Run every command in PowerShell, from the project folder.

### First run

**1. Create the configuration file.** Skip this step if `.env` already exists, because the command overwrites it. Then open `.env` and replace `change_me` with a password.

```powershell
Copy-Item .env.example .env
```

**2. Start the database.** Docker Desktop must be running. The first start creates the tables and views.

```powershell
docker compose up -d --wait
```

**3. Install the Python packages.**

```powershell
uv sync
```

**4. Generate the data.** This writes 15 CSV files to `data/source`.

```powershell
uv run python -m src.generate_data
```

**5. Clean and load the data.** The last line should report 43 rejected rows: they are errors added on purpose, listed in `data/rejects.csv`.

```powershell
uv run python -m src.etl
```

**6. Open the dashboard.** It opens at <http://localhost:8501>. Press `Ctrl+C` in the terminal to stop it. The maps need an internet connection.

```powershell
uv run streamlit run dashboard.py
```

### Next runs

The data stays in the database, so two commands are enough:

```powershell
docker compose up -d --wait
uv run streamlit run dashboard.py
```

To get data that ends today, repeat steps 4 and 5. This replaces the loaded data.

### Stop or reset

| Command | Effect |
| --- | --- |
| `docker compose stop` | Stops the database and keeps the data |
| `docker compose down -v` | **Deletes** the database and its data. Needed after editing `sql/`; then repeat steps 2, 4 and 5 |

## Other commands

| Command | Purpose |
| --- | --- |
| `uv run python -m src.daily_report` | Air quality report for the last complete day, in `data/reports` |
| `uv run python -m src.daily_report --schedule` | Same report every day at 07:00, while the command is running |
| `uv run pytest` | 13 tests. They need the database but do not change its data |
| `uv run ruff check .` | Code quality check |
| `uv run --with typst python rapport/source/build.py` | Rebuilds the PDF report from `rapport/source/rapport.typ` |
| `uv run --with playwright python rapport/source/figures.py` | Redraws the PNG figures from the loaded data. Needs Microsoft Edge and an internet connection |

The numbers in the report text are written by hand. If you load new data and redraw the figures, check that the text still matches.

## Troubleshooting

| Problem | Solution |
| --- | --- |
| `failed to connect to the docker API` | Start Docker Desktop and wait until it is ready |
| `port is already allocated` or `ports are not available` | Change `POSTGRES_PORT` in `.env`, then repeat step 2 |
| `password authentication failed` | The password is fixed when the database is first created. Put the original one back in `.env`, or reset the database |
| `The database is empty` in the dashboard | Run steps 4 and 5 |
| `relation "..." does not exist` | The database was created with older SQL files. Reset it |

## Project structure

| File | Task |
| --- | --- |
| `sql/01_tables.sql` | 9. Tables and constraints |
| `sql/02_views.sql` | 9. Business questions (`q1` to `q5`) and two analytical views (`a1`, `a2`) |
| `src/generate_data.py` | 9. Realistic dataset |
| `dashboard.py` | 10. KPIs, heat maps, filters |
| `src/etl.py` | 11. Extract, transform, load |
| `src/daily_report.py` | 11. Daily report |
| `src/db.py` | Database connection shared by all programs |
| `tests/test_project.py` | Test scenarios |
| `rapport/` | Report, figures, screenshots and their sources |

The CO2 emissions per km and the intervention costs are assumptions, defined at the top of `src/generate_data.py`.
