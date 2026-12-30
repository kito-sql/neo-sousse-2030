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
| Query performance | Index on `sensor_reading(ts)`: Q1 takes 0.16 ms instead of 4.16 ms (42,614 readings, best of 9 runs). Q2-Q5 take under 1 ms, `a1` and `a2` 40 and 30 ms |
| Interface | English and French, abbreviations explained, one page, six lazy-loaded tabs including a live replay, Coastal Civic Console theme (IBM Plex Sans/Mono), URL-bound Filters popover, ECharts charts, Plotly maps, SQL popovers, Data quality expander |
| Data and test scenarios | Dirty rows are injected and rejected by the ETL; 16 tests |
| Innovative queries | `a1`: delay between traffic and pollution. `a2`: abnormal sensor readings |

## Removed

| Removed | Reason |
| --- | --- |
| 17 of 32 tables: AI models, certification bodies, specialties, cost references, emission factors, stations, eco actions, status history, metric types, ETL logs... | Not in the PDF. What the PDF does ask for is now a column or a view |
| Roles and privacy layer (4 database users) | Not in the PDF |
| TimescaleDB, compression, continuous aggregate | Optional in the PDF; not useful for this volume |
| OpenStreetMap, Open-Meteo and emission-factor connectors | Not in the PDF. Replaced on 2026-12-29 by one short program, `src/fetch_real_data.py` |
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
| Heat map hid the least polluted district (scale started at the minimum) | Scale starts at 0 |
| All data was synthetic | Real PM2.5, routes, day/night and published CO2 factors since 2026-12-29 |
| Report had no keys table and no link to the specification | Section 4.4 and Annexe B added |
| Dashboard sidebar crowding, inconsistent chart engines, missing alt text, and rescaled heat map under single-district filter | Redesigned with locked light Coastal Civic Console theme (`.streamlit/config.toml`), top-bar Filters popover (`bind="query-params"`), `st.card` panels with SQL popovers, ECharts + Plotly maps with fixed citywide scale, 90% SLA line, textual status labels, Data quality expander, and `alt=` on all displays |

Open:

| Issue | Action |
| --- | --- |
| Author and supervisor names missing in the report | To be filled in by the authors |
| The PDF does not define the "saving" of a predictive intervention | Assumption used: average curative cost for the same sensor type minus actual cost. Confirm with the supervisor |
| Intervention costs are assumptions; CO2 factors are for average cars | State it during the presentation |
| PM2.5 comes from a model with one point every 11 km: two pairs of districts have equal values | State it during the presentation |
| `a1` compares real pollution with simulated traffic | No conclusion possible without real traffic counts |
| The dashboard shows citizens' names (question 3) | Acceptable because the people are fictional |
| Map backgrounds need an internet connection | Check the connection before the presentation |
| The daily report runs only while its command is running | Enough for a demonstration |
