# Project tracking

Audit of 2026-12-28 against `__PM 26-27_.pdf`. The previous, larger version is commit `38155c0`.

## Tasks

| # | Task in the PDF | Status | Where |
| --- | --- | --- | --- |
| 1 | E/A diagram | Done | Report, section 1 |
| 2 | Cardinalities and constraints | Done | Report, section 2 |
| 3 | Relational model | Done | Report, section 3 |
| 4 | Redundancy analysis | Done | Report, section 4 |
| 5 | Functional dependencies | Done | Report, section 5 |
| 6 | Keys | Done | Report, section 6 |
| 7 | Normal forms | Done | Report, section 7 |
| 8 | BCNF decomposition | Done | Report, section 8 |
| 9 | Tables, dataset, views | Done | `sql/`, `src/generate_data.py` |
| 10 | Dashboard with KPIs and heat maps | Done | `dashboard.py` |
| 11 | ETL and periodic analysis | Done | `src/etl.py`, `src/daily_report.py` |

| Evaluation criterion | Answer |
| --- | --- |
| Modelling | 15 tables, all in BCNF |
| Query performance | Index on `sensor_reading(ts)`: Q1 takes 0.18 ms instead of 5.4 ms (51,428 readings, best of 7 runs). Q2-Q5 take under 1 ms, `a1` and `a2` about 40 ms |
| Interface | One page, five tabs, district and period filters |
| Data and test scenarios | Dirty rows are injected and rejected by the ETL; 13 tests |
| Innovative queries | `a1`: delay between traffic and pollution. `a2`: abnormal sensor readings |

## Removed

| Removed | Reason |
| --- | --- |
| 17 of 32 tables: AI models, certification bodies, specialties, cost references, emission factors, stations, eco actions, status history, metric types, ETL logs... | Not in the PDF. What the PDF does ask for is now a column or a view |
| Roles and privacy layer (4 database users) | Not in the PDF |
| TimescaleDB, compression, continuous aggregate | Optional in the PDF; not useful for this volume |
| OpenStreetMap, Open-Meteo and emission-factor connectors | Not in the PDF, which asks for coherent and realistic data |
| 4 of 6 innovative views | Two are enough for the criterion |
| 7 dashboard pages, custom styles, logos, own data layer | One page covers task 10 |
| HTML copy of the report, data dictionary, demo guide, benchmark log | Repeated the report or the code |
| 7 of 8 trigger rules | They protected removed tables or rules absent from the PDF |
| 28 of 29 indexes, 9 Python packages | Unused, or no measurable gain |

## Issues

Fixed:

| Issue | Solution |
| --- | --- |
| "Last 24 hours" became empty one day after loading | Periods are relative to the latest loaded data |
| A failed ETL left a half-loaded database | Single transaction |
| Savings included rejected interventions | Only AI-approved interventions count |
| Personal data readable through ETL logs and roles | The logs and roles no longer exist |
| Wrong station positions, two air quality scales, contradictory energy figures | The parts concerned were removed |
| Tests overwrote the loaded data (found during this rewrite) | Tests run in a transaction that is rolled back |
| Maps centred on the ocean with Plotly 7, unreadable sensor identifiers | Explicit map centre, identifiers converted to text |

Open:

| Issue | Action |
| --- | --- |
| Author and supervisor names missing in the report | To be filled in by the authors |
| The PDF does not define the "saving" of a predictive intervention | Assumption used: average curative cost for the same sensor type minus actual cost. Confirm with the supervisor |
| CO2 per km and intervention costs are assumptions | State it during the presentation |
| `a1` finds a one-hour delay because the generator creates it | It shows that the query works, not a real result |
| The dashboard shows citizens' names (question 3) | Acceptable because the data is synthetic |
| Map backgrounds need an internet connection | Check the connection before the presentation |
| The daily report runs only while its command is running | Enough for a demonstration |
