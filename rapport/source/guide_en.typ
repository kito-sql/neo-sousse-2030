// Coastal Civic Console design tokens (unified with dashboard.py & figures.py)
#let marine = rgb("#164E63")
#let marine-soft = rgb("#EEF3F5")
#let teal = rgb("#0F766E")
#let amber = rgb("#B45309")
#let ink = rgb("#14212B")
#let muted = rgb("#4A5A67")
#let grey = muted
#let rule = rgb("#CBD5DC")
#let rule-light = rgb("#E2E8F0")
#let surface = rgb("#F6F8F9")

#set document(title: "Neo-Sousse 2030: presentation guide")
#set text(font: "Segoe UI", size: 9.8pt, fill: ink, lang: "en")
#set par(leading: 0.60em, spacing: 0.82em)
#set page(paper: "a4", margin: (x: 2.05cm, top: 1.95cm, bottom: 1.85cm), numbering: "1",
  header: context if counter(page).get().first() > 1 {
    set text(8.6pt, fill: muted)
    [#text(fill: marine, weight: "semibold")[Neo-Sousse 2030] #h(1fr) Presentation guide]
    v(-5pt); line(length: 100%, stroke: 0.5pt + rule)
  },
  footer: context {
    set text(8.6pt, fill: muted)
    line(length: 100%, stroke: 0.5pt + rule-light)
    v(-4pt)
    [Oral defense reference #h(1fr) #counter(page).display("1")]
  })
#show raw: set text(font: "Consolas", fill: ink, size: 0.96em)
#show raw.where(block: true): it => block(width: 100%, fill: surface, inset: (x: 10pt, y: 8pt),
  radius: 3pt, stroke: (left: 2pt + marine, rest: 0.5pt + rule-light), breakable: false,
  text(size: 8.8pt, it))
#show heading.where(level: 1): it => block(above: 1.65em, below: 0.85em, sticky: true, width: 100%, [
  #text(14.5pt, weight: "bold", fill: marine, it)
  #v(-0.45em)
  #line(length: 100%, stroke: 0.75pt + rule)
])
#show heading.where(level: 2): it => block(above: 1.35em, below: 0.55em, sticky: true,
  text(11.3pt, weight: "semibold", fill: ink, it))
#set list(indent: 0.4em, spacing: 0.55em)
#set enum(indent: 0.4em, spacing: 0.55em)
#let tab(cols, head, ..cells, align: left) = block(above: 0.9em, below: 1.1em, {
  set text(size: 9.2pt); set par(leading: 0.55em)
  show table: set block(breakable: false)
  table(columns: cols, align: align, inset: (x: 7pt, y: 5.5pt),
    stroke: (x, y) => (
      top: if y == 0 { 1pt + marine },
      bottom: if y == 0 { 0.75pt + rule } else { 0.5pt + rule-light }),
    fill: (x, y) => if y == 0 { marine-soft },
    table.header(..head.map(c => text(fill: marine, weight: "bold", c))), ..cells) })
#let note(body) = block(width: 100%, inset: (left: 12pt, y: 8pt, right: 11pt), fill: surface,
  stroke: (left: 2.5pt + marine, rest: 0.5pt + rule-light), radius: (right: 2pt), body)
#let qa(q, a) = block(breakable: false, above: 0.78em, below: 0pt,
  inset: (left: 9pt, bottom: 4pt), stroke: (left: 1.5pt + rule-light))[
  #text(fill: marine, weight: "semibold")[#q]
  #v(-0.4em)
  #a]

// Masthead
#block(width: 100%, inset: (left: 14pt, top: 2pt, bottom: 4pt),
  stroke: (left: 4pt + marine))[
  #text(8.8pt, fill: marine, weight: "semibold")[Oral presentation reference]
  #v(0.15em)
  #text(25pt, weight: "bold", fill: marine, tracking: -0.02em)[Neo-Sousse 2030]
  #v(0.1em)
  #text(12.2pt, fill: ink)[Presentation guide: the project explained, with questions and answers]
]
#v(0.35em)
#line(length: 100%, stroke: 0.75pt + rule)

= 1. The project in 30 seconds

#note[Neo-Sousse 2030 is a data platform for a smart city, based on the real city of Sousse. It uses *real data* for air pollution, roads and CO₂ factors, and simulates the rest. It collects data about *sensors, maintenance, citizens and autonomous vehicles*, removes the errors, stores the rest in a *PostgreSQL* database, and shows the results in an interactive *Streamlit* dashboard. It answers five questions a city manager would ask, such as "Which areas are the most polluted today?"]

= 2. How it works

#align(center, image("../graphiques/01_architecture_en.png", width: 84%))

+ *Prepare.* Python programs download the real data, simulate the rest, and create 15 CSV files.
+ *Clean and load (ETL).* A second program removes wrong rows, keeps the reason for each rejection, and loads the rest.
+ *Store.* PostgreSQL holds 15 tables and enforces the rules. Seven SQL views compute the answers.
+ *Show.* The dashboard reads the views and draws charts, maps and tables.
+ *Report.* Another program writes a daily air quality report.

== What is real and what is simulated

#tab((1fr, 1fr), ([Real, from public sources], [Simulated by our program]),
  [PM2.5 for each hour over 60 days (CAMS atmospheric model, through Open-Meteo)], [Traffic, energy, waste and lighting values],
  [District centres and 30 road routes: distance, duration, path (OpenStreetMap, OSRM)], [Sensors and their status, maintenance, costs, AI verdicts],
  [CO₂ factors (Ember, UK government, IEA, Toyota)], [Citizens, vehicles, and which trips they make])

#pagebreak()
== Numbers to remember

#tab((1fr, 1fr, 1fr, 1fr), ([Database], [Data], [Quality], [Speed]),
  [15 tables, all in BCNF; 7 views], [48,148 rows, including 42,614 readings over 60 days (8,640 real PM2.5 values)],
  [43 bad rows rejected; 14 tests passed], [The 5 business questions each take under 1 ms])

== What the real data shows

- The air is fairly clean: about 8 µg/m³ on average, and only *2 days out of 59* above the WHO daily limit.
- Pollution is highest *in the evening*, around 20:00, and lowest in the middle of the day.
- A real pollution episode happened on *9 December*: 48.2 µg/m³ at 20:00, when about 10 is usual.

== The five answers

#tab((1.5fr, 2.2fr), ([Question], [Answer with the current data]),
  [1. Most polluted zones, last 24 h], [Sidi Abdelhamid (7.3 µg/m³), then Hammam Sousse and Sousse Riadh (7.1). All six are below the WHO limit of 15.],
  [2. Sensor availability], [100% in Akouda and Sousse Riadh; lowest in Hammam Sousse (40%). Whole city: 22 of 30 (73%).],
  [3. Most engaged citizens], [Khalil Bouzid (98.8 out of 100), Nour Trabelsi (96.6), Rami Bouzid (92.5). Fictional people.],
  [4. Predictive interventions this month], [25 in December 2026, of which 23 approved. Savings: 18,723 TND.],
  [5. Best trips for CO₂], [Akouda to Sidi Abdelhamid, by a hydrogen shuttle: 2.12 kg saved. It is the longest route.])

#text(size: 9.5pt, fill: grey)[These numbers match the French report. If you download newer data, they will change: read them from the dashboard.]

#pagebreak()
= 3. Demo plan (about 5 minutes)

Before you start: open Docker Desktop, check the internet connection (needed for the maps), then run:

```powershell
docker compose up -d --wait
uv run streamlit run dashboard.py
```

+ *Top of the page:* read the four indicators, then point to the sources line. Say that there are no physical sensors, and which data is real or simulated.
+ *Air quality tab:* show the `7d / 14d / 30d / 60d` history selector, the pollution map (sensor-site dots on a fixed `0–35 µg/m³` scale), and the ECharts hourly heatmap with its evening peak. Say that this data is real.
+ *Filter:* open the top-right *Filters* popover, select a single district (e.g. Akouda), and show that KPIs, tables and charts update while the map color scale stays fixed at `0–35 µg/m³` (so a clean district never turns dark red). Click *SQL* on a card to show the live query.
+ *Sensors tab:* show availability against the 90% SLA line, status breakdown by sensor type, and the abnormal readings.
+ *Maintenance tab:* show mean cost by nature, monthly trend, the 25 predictive interventions and the savings breakdown.
+ *Vehicles tab:* show the fleet map (marine shuttles, teal sweepers, amber waste trucks — no red for normal categories), CO₂ saved by energy type, and the best trips. Say that trips are simulated but follow real roads.
+ *Data quality (optional):* expand *Data quality and daily report* at the bottom to show the 15 table row counts, the 43 rejected ETL rows, and the downloadable daily report.
+ *A rule in action (optional):* open the database with the first command, then paste the SQL.

```powershell
docker compose exec db psql -U postgres -d neosousse
```
```sql
BEGIN;
INSERT INTO intervention
  SELECT 999, sensor_id, now(), 'corrective', 30, 100, 1, 'approved', 0.9
  FROM sensor LIMIT 1;
INSERT INTO intervention_technician VALUES (999, 1, 'performer');
COMMIT;   -- refused: "needs one performer and one validator"
```

Nothing is saved, because the database refuses the whole transaction. Type `\q` to leave.

*If the live demo fails*, use the screenshots in `rapport/captures`.

#pagebreak()
= 4. Questions and answers

Each answer is short enough to say aloud.

== General

#qa[What problem does the project solve?][City data is spread over several services. We put it in one clean database, so it can be compared and used for decisions.]
#qa[Who would use it?][City managers, maintenance teams, and staff who follow air quality or the vehicle fleet.]
#qa[You have no sensors. Where does the data come from?][From public sources, all listed in the References chapter of the report. The air sensors in our database are virtual: they receive the values of the CAMS model. The other sensors receive simulated values.]
#qa[Is the data real?][Partly. Air pollution, district positions, routes and CO₂ factors are real and come from public sources. The other sensors, maintenance, citizens and vehicles are simulated, because we found no public data for Sousse. The specification only asks for coherent and realistic data.]
#qa[Were the PM2.5 values measured by sensors in Sousse?][No. They come from CAMS, the European atmospheric model, which combines observations and calculations. We found no open street-level measurements for Sousse.]
#qa[Why do some districts have exactly the same pollution values?][The model has one point about every 11 km, and our districts are close together. Medina and Jawhara share the same values, and so do Riadh and Hammam Sousse.]
#qa[Is the air in Sousse clean?][According to the model, mostly yes for these two months: only 2 days out of 59 were above the WHO daily limit, 6 and 9 December. The average is about 8 µg/m³. The WHO yearly guideline is stricter (5), and two months cannot represent a full year.]
#qa[Why did you not use real citizens?][It would be a privacy problem, and no public data exists. Fictional people are enough to show that question 3 works.]
#qa[How did you simulate the rest?][Traffic has peaks around 8:00 and 18:00, bins fill during the day and are emptied at 5:00, and street lights follow the real day and night. We also added errors and faults on purpose. The real PM2.5 values are never changed, and a test checks this.]
#qa[Does the project need the internet to get the data?][No. The downloaded files are kept in `data/real`. Only the map backgrounds need a connection.]
#qa[Did you cover all the requirements?][Yes, all 11 tasks. Annexe B of the report shows where each one is answered. The vehicle trips and the AI verdict are simulated, and we say so.]
#qa[What is original in your work?][Two extra analyses: the delay between traffic and pollution, and the detection of abnormal sensor readings. Both are written in pure SQL.]

== Database design

#qa[Why 13 entities but 15 tables?][Two associations are many-to-many: intervention--technician and citizen--consultation. Each one becomes its own table.]
#qa[What is a weak entity? Give an example.][An entity that cannot be identified alone. A reading needs its sensor: its key is the sensor plus the time. Trips, positions and mobility preferences work the same way.]
#qa[Why is there a district table? It is not described in the specification.][Questions 1 and 2 ask for results by zone and by district, so we need it.]
#qa[Why is the intervention--technician cardinality (2,N)?][The specification requires at least two technicians: one performs the work and another validates it. More than two is allowed.]
#qa[Why is the AI validation not a separate table?][Each intervention receives exactly one verdict, so the verdict and its confidence are simple attributes. If one intervention could have several validations, we would create a table.]
#qa[Why is the installation date in the sensor table and not in the owner table?][It depends on the sensor. One owner has many sensors, installed on different dates.]
#qa[Why use a UUID for sensors only?][The specification asks for it. A UUID can be created by any partner without a conflict. For the other tables, a small number or a natural key such as the license plate is simpler.]
#qa[Why separate the sensor type from the sensor?][The measure and the unit depend on the type, not on the sensor. Without this table, "PM2.5" and "µg/m³" would be repeated for every sensor.]
#qa[Is there any redundancy left?][Two columns are kept on purpose, because the specification asks for them: the CO₂ saved by a trip and the engagement score. They cannot be computed from the other stored data.]

== Normalisation

#qa[Explain the normal forms simply.][*1NF:* one value per cell. *2NF:* every column depends on the whole key. *3NF:* no column depends on another non-key column. *BCNF:* the left side of every dependency is a candidate key.]
#qa[What is a functional dependency?][A → B means that if you know A, you know B. For example, a sensor's identifier gives its type and its status.]
#qa[How do you know your tables are in BCNF?][We listed the dependencies of each table. In every one, the left side is a candidate key.]
#qa[Citizen has two keys, the identifier and the email. Is that a problem?][No. Both are candidate keys, so BCNF is respected. We chose the identifier as primary key because an email can change.]
#qa[Show a BCNF decomposition.][Start with R(sensor, time, value, type, measure, unit). Type → measure, unit is not based on a key, so we take out the table of types. Sensor → type is not either, so we separate sensors from readings. We get three tables.]
#qa[Is the decomposition lossless?][Yes. At each step, the shared column is the key of one of the two resulting tables. The dependencies are also preserved.]
#qa[Does BCNF make queries slower?][It adds some joins, but the small tables are quick to join. Our five business questions still take under 1 ms each.]

== SQL and rules

#qa[How do you enforce the two-technician rule?][In two parts. The primary key (intervention, technician) stops one person from holding both roles. A trigger checks that there is at least one performer and one validator.]
#qa[Why is the trigger deferred?][The intervention must be inserted before its technicians. An immediate check would always fail, so the check waits until COMMIT.]
#qa[Why not use a CHECK constraint?][A CHECK only sees one row. This rule concerns several rows in another table.]
#qa[Why put the rules in the database and not in Python?][They then apply to every program that writes data, not only to ours.]
#qa[Why use views?][Each question has a name and is written once. The dashboard and the tests use the same calculation.]
#qa[Why does "last 24 hours" not use the current time?][It is counted from the latest loaded reading. With the current time, the result would become empty one day after loading.]
#qa[How are the savings calculated?][Average curative cost for the same sensor type, minus the real cost of the predictive intervention. Only approved interventions count. The specification does not define "saving", so this is our assumption.]
#qa[How is the CO₂ saved calculated?][Distance × (208 g/km for a petrol car − the vehicle's emissions). The published factors give about 163 g for hybrid, 114 for electric and 92 for hydrogen. The distance is the real road distance.]
#qa[Why does an electric vehicle not have zero emissions?][We count the production of the energy too. Electricity in Tunisia comes mostly from gas: about 560 g of CO₂ per kWh in 2025.]
#qa[Are these CO₂ factors exact for your vehicles?][No. They are for average cars; a shuttle or a truck uses more energy. We also assume that the hydrogen is made from natural gas, today the most common method.]
#qa[What do the two extra views do?][`a1` calculates the correlation between traffic and pollution with a delay of 0 to 4 hours. `a2` finds readings more than 3 standard deviations away from what the same sensor usually measures at the same hour.]
#qa[The correlation between traffic and pollution is only 0.09. Is that a failure?][No, it is expected. The pollution is real but the traffic is simulated, so we cannot conclude anything about Sousse. The query is ready for real traffic counts.]
#qa[Are the abnormal readings sensor faults?][Not always. For air, the 103 abnormal values are real pollution episodes, for example 48.2 µg/m³ in Sousse Medina on 9 December at 20:00, when about 10 is usual. The 20 others come from simulated sensors.]
#qa[Why is pollution higher in the evening?][The data shows a peak around 20:00. Evening traffic, heating and calmer air at night are possible reasons, but our data cannot prove which one.]
#qa[Why compare a reading with the same hour of the day?][Otherwise the usual evening peak would look like an anomaly, and a strange value at night could be missed.]

== Performance

#qa[How did you make the queries fast?][With one index on the reading date. Question 1 went from 4.16 ms to 0.16 ms, about 26 times faster.]
#qa[Why only one index?][Primary keys are already indexed, and the other tables are small. Each extra index takes space and slows down loading.]
#qa[How did you measure it?][With `EXPLAIN ANALYZE`, taking the best of 9 runs, with and without the index.]
#qa[Which queries are the slowest?][The two analyses, at about 40 and 30 ms, because they read the whole history.]
#qa[What if you had millions of readings?][We would split the table by date, or use TimescaleDB, and store hourly averages. The table structure would stay the same.]

== Technologies

#qa[Why PostgreSQL?][It is free, reliable and recommended in the specification. We use its constraints, deferred triggers, window functions, correlation function and fast COPY loading.]
#qa[Why not TimescaleDB?][It is optional. An earlier version used it, but one simple index is enough for about 43,000 readings, so we removed it.]
#qa[Why not a NoSQL database?][Our data is structured and strongly linked, and the rules matter. That is what a relational database does best.]
#qa[Why Streamlit and not React or Power BI?][Streamlit lets us build the page in Python, with filters and tabs, and without JavaScript. React would take much longer for the same result.]
#qa[Why Plotly and ECharts?][Plotly draws the interactive geographic maps (with Carto Positron backdrop), while Streamlit's built-in ECharts renders the heatmap, bars, trend lines and SLA markers with zero extra dependencies.]
#qa[Where does the real data come from, technically?][From two free web services, called by `fetch_real_data.py`. Open-Meteo gives the pollution and the day/night hours. OSRM calculates routes on OpenStreetMap roads. We save the answers as CSV files.]
#qa[What if one of these services stops working?][The project still runs, because the files are saved. If a download contains missing values, that file is not replaced.]
#qa[Are you allowed to use this data?][Yes, with credit to the sources. Open-Meteo data is under the CC BY 4.0 licence and OpenStreetMap under the ODbL. Every source is listed in the report, and each chart names its own.]
#qa[What is Docker for?][It starts the same PostgreSQL version on any computer with one command, and creates the tables automatically.]
#qa[What is uv?][A tool that installs the exact same versions of the Python packages on every computer.]

== ETL and automation

#qa[What does ETL mean here?][Extract: read 15 CSV files. Transform: remove bad rows. Load: copy the clean rows into PostgreSQL.]
#qa[Which errors do you detect?][Duplicates, missing values, negative values, unknown sensors, and interventions without both technicians: 43 rows in total. Each rejected row is saved with its reason.]
#qa[What happens if the loading fails halfway?][Nothing changes. Everything runs in one transaction, so the previous data stays in place.]
#qa[Can you run the ETL twice?][Yes. It replaces the data completely, so the result is the same. A test checks this.]
#qa[Is replacing everything a good method?][It is simple and safe at this size. With large data, we would load only the new rows.]
#qa[What is automated?][The daily air quality report. With `--schedule`, it runs every day at 7:00, as long as the program stays open. In production, we would use the system scheduler.]

== Dashboard and charts

#qa[Why a heat map?][It shows immediately where the problem is. The second heat map, by district and hour, shows when it happens.]
#qa[Why do all the zones have almost the same colour on the map?][The real differences are small (5.5 to 7.1 µg/m³ over the last 7 days), and the color scale is intentionally locked to `0–35 µg/m³` before filtering so clean districts stay pale sand instead of appearing falsely crimson. Dots mark each sensor site; exact values are in the table below.]
#qa[Is the dashboard in real time?][It reads the database and keeps results for 60 seconds. The data itself is loaded by the ETL, not received live.]
#qa[Do the filters apply to everything?][No. The district filter (`Filters` popover, URL-synced) applies to air quality, sensors, maintenance nature/cost/trend charts, trips and CO₂ by energy. Predictive savings, citizens, the vehicle fleet map and the traffic-pollution lag cover the whole city.]

== Tests, security and limits

#qa[How did you test the project?][With 14 automatic tests: 2 for the ETL, 1 for the real data, 5 for the technician rule, 5 for the business questions and 1 for the extra analyses. The SQL results are compared with the source data in Python.]
#qa[Do the tests change the database?][No. They run in a transaction that is cancelled at the end.]
#qa[How is it protected?][The password is in a private file that is not in Git, the database only accepts connections from the local computer, and query values are sent separately from the SQL, which prevents SQL injection.]
#qa[What about citizens' personal data?][The people are fictional. For real use, we would add accounts, access rights and anonymised names. This is not done yet.]
#qa[Is there a real AI?][No. The specification asks to record an AI validation, so we store a verdict and a confidence level. The generator produces them.]
#qa[Are the vehicles really tracked in real time?][No. The trips are simulated, but they follow real roads. The table is ready to receive real positions, with one row per vehicle and time.]
#qa[What are the main limits?][Air data from a model that is not precise inside a city, simulated traffic and maintenance, assumed costs, and no user accounts.]
#qa[What would you do next?][Get real traffic counts from the municipality, install real sensors, add user accounts, and load data continuously.]
#qa[What was the hardest part?][_Answer with your own experience._ One good example is the two-technician rule: it concerns several rows, so it needed a deferred trigger.]
#qa[Who did what in the team?][_Prepare this answer together before the presentation._]

= 5. Words to know

#tab((0.9fr, 2.6fr), ([Word], [Simple meaning]),
  [PM2.5], [Very fine particles in the air. The WHO limit is 15 µg/m³ on average over 24 hours.],
  [KPI], [Key performance indicator: an important number shown at the top of the dashboard.],
  [Primary key], [The column or columns that identify each row.],
  [Foreign key], [A column that points to a row in another table.],
  [Candidate key], [Any minimal set of columns that could be the primary key.],
  [View], [A saved query that is used like a table.],
  [Trigger], [A function the database runs automatically when data changes.],
  [Transaction], [A group of operations that all succeed or are all cancelled.],
  [Index], [A structure that finds rows quickly, like the index of a book.],
  [Z-score], [How many standard deviations a value is from the average.],
  [Predictive, corrective, curative], [Before a failure; to fix a fault; to repair after a breakdown.])

= 6. Data sources

We have no physical sensors, so we name our sources. Consulted on 29 December 2026.

#tab((1.15fr, 2.4fr), ([Data], [Source]),
  [PM2.5 for each hour], [Copernicus Atmosphere Monitoring Service (CAMS), through #link("https://open-meteo.com/en/docs/air-quality-api")[Open-Meteo], CC BY 4.0],
  [Day and night], [#link("https://open-meteo.com/en/docs")[Open-Meteo], CC BY 4.0],
  [Districts and roads], [© #link("https://www.openstreetmap.org/copyright")[OpenStreetMap] contributors, ODbL; routes by #link("https://project-osrm.org")[OSRM]],
  [Electricity in Tunisia], [Ember (2026), processed by #link("https://ourworldindata.org/grapher/carbon-intensity-electricity")[Our World in Data]],
  [Petrol, hybrid and electric cars], [UK government, #link("https://www.gov.uk/government/publications/greenhouse-gas-reporting-conversion-factors-2026")[conversion factors 2026]],
  [Hydrogen], [IEA, #link("https://www.iea.org/reports/global-hydrogen-review-2024/ghg-emissions-of-hydrogen-and-its-derivatives")[Global Hydrogen Review 2024], and #link("https://media.toyota.co.uk/wp-content/uploads/sites/5/pdf/230123M-Mirai-Tech-Spec.pdf")[Toyota Mirai specification]],
  [PM2.5 limit], [WHO, #link("https://www.who.int/publications/i/item/9789240034228")[Global air quality guidelines] (2021)])

= 7. Tips for difficult moments

- *You do not know the answer:* "We did not study that point. I would check it by..." is better than guessing.
- *A choice is criticised:* give the reason, then the limit. "It is enough for this size. With more data, we would..."
- *The data is criticised:* say early what is real and what is simulated. The question then loses its force.
