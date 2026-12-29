"""Génère toutes les figures PNG du rapport (rapport/graphiques).

À lancer depuis la racine du projet, base de données chargée :
    uv run --with playwright python rapport/source/figures.py
Utilise Microsoft Edge pour le rendu ; les deux cartes demandent une connexion internet.
"""

import json
import os
import sys
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import plotly.express as px  # noqa: E402
import plotly.graph_objects as go  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402
from plotly.offline import get_plotlyjs  # noqa: E402

from src.db import connect, query  # noqa: E402

OUT = ROOT / "rapport" / "graphiques"
FONT = "Segoe UI, Arial, sans-serif"
INK, GREY, GRID, AXIS = "#191919", "#555555", "#e7e7e7", "#c2c2c2"
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
W, H = 1200, 675
MAP = {"style": "carto-positron", "center": {"lat": 35.848, "lon": 10.61}, "zoom": 11.1}
MAP_H = 900
# Écrit les étiquettes de layout.meta par-dessus la carte, à côté de chaque zone.
MAP_LABELS = """() => {
  const g = document.getElementById('g'), sub = g._fullLayout.map._subplot;
  const box = sub.div.getBoundingClientRect();
  for (const d of g.layout.meta || []) {
    const at = sub.map.project([d.lon, d.lat]), e = document.createElement('div');
    e.innerHTML = `<b>${d.name}</b><br>${d.value}`;
    e.style = `position:absolute;top:${box.top + at.y - 26}px;font:19px/26px Segoe UI, Arial;`
      + `color:#191919;background:#ffffffe6;border-radius:4px;padding:1px 7px;`
      + (d.east ? `left:${box.left + at.x + 78}px`
                : `text-align:right;right:${innerWidth - box.left - at.x + 78}px`);
    document.body.appendChild(e);
  }
}"""

# --- Schémas (SVG) ----------------------------------------------------------------


def text(x, y, s, size=19, color=INK, weight=400, anchor="start", extra=""):
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{weight}" '
            f'text-anchor="{anchor}" {extra}>{escape(s)}</text>')


def rect(x, y, w, h, fill="#fff", stroke="#5b6b7f", r=6, sw=1.6):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="{sw}"/>')


def line(points, arrow=False, dash=False):
    p = " ".join(f"{x},{y}" for x, y in points)
    return (f'<polyline points="{p}" fill="none" stroke="#5b6b7f" stroke-width="2" '
            f'{"marker-end=\"url(#a)\"" if arrow else ""} '
            f'{"stroke-dasharray=\"7 5\"" if dash else ""}/>')


def svg(w, h, title, body):
    return w, h, (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'font-family="{FONT}"><defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" '
        f'markerWidth="8" markerHeight="8" orient="auto"><path d="M0 0L10 5L0 10z" '
        f'fill="#5b6b7f"/></marker></defs><rect width="100%" height="100%" fill="#fff"/>'
        + text(40, 48, title, 28, weight=600) + "".join(body) + "</svg>")


def box(x, y, w, h, title, lines, fill="#eef4fc", tsize=22, lsize=18):
    y0 = y + (h - 48 - 26 * len(lines)) / 2  # texte centré en hauteur
    out = [rect(x, y, w, h, fill), text(x + w / 2, y0 + 28, title, tsize, weight=600,
                                        anchor="middle")]
    out += [text(x + w / 2, y0 + 60 + 26 * i, s, lsize, GREY, anchor="middle")
            for i, s in enumerate(lines)]
    return "".join(out)


def architecture():
    b = [
        box(40, 110, 290, 190, "1. Génération", ["Python (random, math)", "pandas",
                                                 "", "src/generate_data.py"]),
        box(440, 110, 290, 190, "2. ETL", ["pandas (nettoyage)", "psycopg 3 (COPY)",
                                           "", "src/etl.py"]),
        rect(840, 80, 330, 440, "#f7f7f7", AXIS),
        text(1005, 110, "Docker Compose", 18, GREY, 600, "middle"),
        box(865, 130, 280, 190, "3. PostgreSQL 17", ["15 tables, contraintes",
            "1 règle par trigger, 1 index", "", "sql/01_tables.sql"], "#dfeefd"),
        box(865, 380, 280, 120, "7 vues SQL", ["q1 à q5, a1, a2", "sql/02_views.sql"], "#dfeefd"),
        box(1280, 110, 290, 190, "4. Tableau de bord", ["Streamlit", "Plotly", "",
                                                        "dashboard.py"]),
        box(1280, 345, 290, 175, "5. Rapport quotidien", ["Python, fichier Markdown", "",
                                                          "src/daily_report.py"]),
        line([(330, 205), (436, 205)], True), text(383, 192, "CSV", 18, GREY, anchor="middle"),
        line([(730, 205), (861, 205)], True), text(783, 192, "COPY", 18, GREY, anchor="middle"),
        line([(1005, 320), (1005, 376)], True),
        line([(1170, 440), (1225, 440), (1225, 205), (1276, 205)], True),
        line([(1225, 440), (1276, 440)], True), text(1198, 428, "SQL", 18, GREY, anchor="middle"),
        line([(585, 300), (585, 376)], True, True),
        box(440, 380, 290, 120, "Lignes rejetées", ["avec le motif du rejet",
                                                    "data/rejects.csv"], "#fdf1ea"),
        rect(40, 580, 1530, 74, "#f7f7f7", AXIS),
        text(805, 625, "Outils de développement :  uv (dépendances)  ·  pytest (tests)  ·  "
             "Ruff (qualité du code)  ·  python-dotenv (configuration)  ·  Git (versions)",
             20, anchor="middle"),
    ]
    return svg(1610, 690, "Architecture de la plateforme Neo-Sousse 2030", b)


EW, EH, LH = 290, 42, 27  # entité : largeur, en-tête, ligne


def erd():
    x = {"A": 40, "B": 590, "C": 1140, "D": 1690}
    r = {1: 90, 2: 430, 3: 815, 4: 1125}
    ent = {  # nom: (col, rang, table, attributs, nb d'attributs clés, faible)
        "PROPRIÉTAIRE": ("A", 1, "owner", ["owner_id", "owner_type", "name", "address", "phone",
                                           "email"], 1, 0),
        "MESURE": ("B", 1, "sensor_reading", ["ts", "value"], 1, 1),
        "TYPE": ("A", 2, "sensor_type", ["type_code", "measure", "unit"], 1, 0),
        "CAPTEUR": ("B", 2, "sensor", ["sensor_id", "latitude", "longitude", "status",
                                       "installed_on"], 1, 0),
        "INTERVENTION": ("C", 2, "", ["intervention_id", "performed_at", "nature", "duration_min",
                                      "cost_tnd", "co2_reduction_kg", "ai_verdict",
                                      "ai_confidence"], 1, 0),
        "TECHNICIEN": ("D", 2, "technician", ["technician_id", "name", "certification"], 1, 0),
        "ARRONDISSEMENT": ("B", 3, "district", ["district_id", "name", "latitude", "longitude"],
                           1, 0),
        "TRAJET": ("C", 3, "trip", ["started_at", "duration_min", "co2_saved_kg"], 1, 1),
        "VÉHICULE": ("D", 3, "vehicle", ["license_plate", "vehicle_type", "energy"], 1, 0),
        "MOBILITÉ": ("A", 4, "citizen_mobility", ["mode"], 1, 1),
        "CITOYEN": ("B", 4, "citizen", ["citizen_id", "name", "address", "phone", "email",
                                        "engagement_score"], 1, 0),
        "CONSULTATION": ("C", 4, "", ["consultation_id", "title", "held_on"], 1, 0),
        "POSITION": ("D", 4, "vehicle_position", ["ts", "latitude", "longitude"], 1, 1),
    }
    out = []

    def pill(cx, cy, s, sub=None):
        w = 10 * len(s) + 32
        h = 58 if sub else 38
        out.append(rect(cx - w / 2, cy - h / 2, w, h, "#fff3d9", "#b98a1d", 19))
        out.append(text(cx, cy + (0 if sub else 6), s, 19, anchor="middle"))
        if sub:
            out.append(text(cx, cy + 21, sub, 17, GREY, anchor="middle",
                            extra='font-style="italic"'))

    def card(cx, cy, s, anchor="middle"):
        out.append(text(cx, cy, s, 18, "#9a3412", 600, anchor))

    def horizontal(c1, c2, y, name, left, right, sub=None):
        x1, x2 = x[c1] + EW, x[c2]
        out.append(line([(x1, y), (x2, y)]))
        pill((x1 + x2) / 2, y, name, sub)
        card(x1 + 5, y - 11, left, "start")
        card(x2 - 5, y - 11, right, "end")

    def vertical(cx, y1, y2, name, top, bottom):
        out.append(line([(cx, y1), (cx, y2)]))
        pill(cx, (y1 + y2) / 2, name)
        card(cx + 9, y1 + 23, top, "start")
        card(cx + 9, y2 - 10, bottom, "start")

    bottom = {n: r[e[1]] + EH + LH * len(e[3]) + 12 for n, e in ent.items()}
    mid = {c: x[c] + EW / 2 for c in x}
    # propriétaire - capteur, en coude
    xm = (x["A"] + EW + x["B"]) / 2
    out.append(line([(x["A"] + EW, 190), (xm, 190), (xm, 465), (x["B"], 465)]))
    pill(xm, 310, "possède")
    card(x["A"] + EW + 5, 179, "(0,N)", "start")
    card(x["B"] - 5, 454, "(1,1)", "end")
    vertical(mid["B"], bottom["MESURE"], r[2], "mesure", "(1,1)", "(0,N)")
    horizontal("A", "B", 535, "catégorise", "(0,N)", "(1,1)")
    horizontal("B", "C", 535, "subit", "(0,N)", "(1,1)")
    horizontal("C", "D", 500, "mobilise", "(2,N)", "(0,N)", "role")
    vertical(mid["B"], bottom["CAPTEUR"], r[3], "localise", "(1,1)", "(0,N)")
    horizontal("B", "C", 855, "origine", "(0,N)", "(1,1)")
    horizontal("B", "C", 930, "destination", "", "")
    card(x["B"] + EW + 5, 960, "(0,N)", "start")
    card(x["C"] - 5, 960, "(1,1)", "end")
    horizontal("C", "D", 885, "effectue", "(1,1)", "(0,N)")
    vertical(mid["D"], bottom["VÉHICULE"], r[4], "émet", "(0,N)", "(1,1)")
    horizontal("A", "B", 1160, "préfère", "(1,1)", "(0,N)")
    horizontal("B", "C", 1200, "participe", "(0,N)", "(0,N)")
    for name, (c, row, table, attrs, nkey, weak) in ent.items():
        X, Y, h = x[c], r[row], bottom[name] - r[row]
        if weak:
            out.append(rect(X - 5, Y - 5, EW + 10, h + 10, "#fff", r=9))
        out.append(rect(X, Y, EW, h))
        out.append(f'<path d="M{X} {Y + EH}V{Y + 6}a6 6 0 0 1 6 -6H{X + EW - 6}a6 6 0 0 1 6 6'
                   f'V{Y + EH}z" fill="#dfeefd" stroke="#5b6b7f" stroke-width="1.6"/>')
        out.append(text(X + 12, Y + 28, name, 19, weight=700))
        out.append(text(X + EW - 10, Y + 28, table, 16, GREY, anchor="end"))
        for i, a in enumerate(attrs):
            key = i < nkey
            out.append(text(X + 14, Y + EH + 25 + LH * i, a, 19, weight=600 if key else 400,
                            extra='text-decoration="underline"' if key else ""))
    X, Y = 1140, 95
    out += [rect(X, Y, 840, 190, "#fafafa", AXIS), text(X + 20, Y + 32, "Légende", 20, weight=600),
            text(X + 20, Y + 66, "clé", 19, weight=600, extra='text-decoration="underline"'),
            text(X + 110, Y + 66, "identifiant de l'entité", 19),
            rect(X + 20, Y + 82, 62, 28), rect(X + 24, Y + 86, 54, 20),
            text(X + 110, Y + 103, "entité faible : identifiée avec l'entité dont elle dépend", 19),
            text(X + 20, Y + 138, "(min,max)", 18, "#9a3412", 600),
            text(X + 110, Y + 138, "nombre de participations de l'entité la plus proche", 19),
            text(X + 20, Y + 170, "Texte gris à droite du nom : table SQL (si le nom diffère).",
                 19)]
    return svg(2020, 1370, "Diagramme entité-association", out)


def dependencies():
    left = [("district", "district_id", ["name, latitude, longitude"]),
            ("", "name", ["district_id"]),
            ("owner", "owner_id", ["owner_type, name, address, phone, email"]),
            ("sensor_type", "type_code", ["measure, unit"]),
            ("sensor", "sensor_id", ["type_code, owner_id, district_id,",
                                     "latitude, longitude, status, installed_on"]),
            ("sensor_reading", "sensor_id, ts", ["value"]),
            ("technician", "technician_id", ["name, certification"]),
            ("intervention", "intervention_id", ["sensor_id, performed_at, nature, duration_min,",
             "cost_tnd, co2_reduction_kg, ai_verdict,", "ai_confidence"])]
    right = [("intervention_technician", "intervention_id, technician_id", ["role"]),
             ("citizen", "citizen_id", ["name, address, phone, email,", "engagement_score"]),
             ("", "email", ["citizen_id"]),
             ("consultation", "consultation_id", ["title, held_on"]),
             ("vehicle", "license_plate", ["vehicle_type, energy"]),
             ("vehicle_position", "license_plate, ts", ["latitude, longitude"]),
             ("trip", "license_plate, started_at", ["origin_id, destination_id,",
                                                    "duration_min, co2_saved_kg"])]
    out = []
    for x0, kw, vw, rows in ((40, 185, 450, left), (850, 310, 360, right)):
        y = 85
        for rel, key, deps in rows:
            h = 18 + 27 * len(deps)
            if rel:
                out.append(text(x0, y + 18, rel, 18, GREY, 600))
                y += 28
            out += [rect(x0, y, kw, h, "#dfeefd"),
                    text(x0 + kw / 2, y + h / 2 + 6, key, 19, weight=600, anchor="middle"),
                    line([(x0 + kw, y + h / 2), (x0 + kw + 76, y + h / 2)], True),
                    rect(x0 + kw + 80, y, vw, h)]
            out += [text(x0 + kw + 94, y + 29 + 27 * i, d, 19) for i, d in enumerate(deps)]
            y += h + 20
    out += [rect(850, 775, 750, 100, "#fafafa", AXIS),
            text(870, 808, "Boîte bleue : partie gauche (clé candidate). Flèche : « détermine ».",
                 19),
            text(870, 836, "citizen_mobility et participation n'ont aucune dépendance non", 19),
            text(870, 862, "triviale : tous leurs attributs forment la clé.", 19)]
    return svg(1640, 910, "Dépendances fonctionnelles de chaque relation", out)


def bcnf():
    b = [
        box(420, 85, 760, 105, "R (sensor_id, ts, value, type_code, measure, unit)",
            ["clé : (sensor_id, ts), pas en BCNF"], "#fdf1ea", 23, 19),
        line([(620, 190), (300, 286)], True), line([(980, 190), (1130, 286)], True),
        text(800, 246, "Étape 1 : type_code → measure, unit", 20, weight=600, anchor="middle"),
        box(60, 290, 480, 105, "R1 (type_code, measure, unit)", ["table sensor_type, en BCNF"],
            "#e3f6ec", 22, 19),
        box(860, 290, 540, 105, "R' (sensor_id, ts, value, type_code)", ["pas encore en BCNF"],
            "#fdf1ea", 22, 19),
        line([(1000, 395), (800, 491)], True), line([(1260, 395), (1340, 491)], True),
        text(1120, 451, "Étape 2 : sensor_id → type_code", 20, weight=600, anchor="middle"),
        box(560, 495, 430, 105, "R2 (sensor_id, type_code)", ["table sensor, en BCNF"],
            "#e3f6ec", 22, 19),
        box(1130, 495, 430, 105, "R3 (sensor_id, ts, value)", ["table sensor_reading, en BCNF"],
            "#e3f6ec", 22, 19),
    ]
    return svg(1610, 640, "Décomposition en BCNF de la relation des mesures", b)


def etl(loaded, rejected):
    f = lambda n: f"{n:,}".replace(",", " ")  # noqa: E731
    b = [
        box(40, 100, 310, 200, "Extraction", ["pandas.read_csv", "15 fichiers CSV",
                                              f"{f(loaded + rejected)} lignes lues"]),
        box(470, 100, 480, 200, "Transformation", ["doublons, capteurs inconnus", "valeurs "
            "manquantes ou négatives", "interventions sans validateur", "e-mails en minuscules"]),
        box(1070, 100, 430, 200, "Chargement", ["une seule transaction", "TRUNCATE puis COPY",
                                                "ANALYZE", f"{f(loaded)} lignes chargées"],
            "#dfeefd"),
        line([(350, 200), (466, 200)], True), line([(950, 200), (1066, 200)], True),
        line([(710, 300), (710, 386)], True, True),
        box(470, 390, 480, 105, "Rejets", [f"{rejected} lignes, data/rejects.csv"], "#fdf1ea"),
        line([(1285, 300), (1285, 386)], True, True),
        box(1070, 390, 430, 105, "En cas d'erreur", ["les anciennes données sont gardées"],
            "#f7f7f7"),
    ]
    return svg(1540, 530, "Étapes du traitement ETL", b)


# --- Graphiques (Plotly) -------------------------------------------------------------


def style(fig, title, subtitle, x=None, y=None, height=H, **margin):
    m = {"l": 90, "r": 50, "t": 115, "b": 80} | margin
    fig.update_layout(
        width=W, height=height, template="plotly_white", separators=", ", margin=m,
        font={"family": FONT, "size": 19, "color": INK},
        title={"text": f"<b>{title}</b><br><span style='font-size:18px;color:{GREY}'>"
                       f"{subtitle}</span>", "font": {"size": 26}, "x": 0.02, "y": 1 - 30 / height,
               "yanchor": "top"},
        bargap=0.45)
    fig.update_xaxes(title=x, gridcolor=GRID, linecolor=AXIS, zeroline=False,
                     title_font_size=19, title_standoff=14)
    fig.update_yaxes(title=y, gridcolor=GRID, linecolor=AXIS, zeroline=False,
                     title_font_size=19, title_standoff=14, showgrid=fig.layout.meta != "h")
    return fig


def fr(v, n=1):
    return f"{v:,.{n}f}".replace(",", " ").replace(".", ",")


def bars(labels, values, n=1, unit="", horizontal=False, color=BLUE):
    t = [fr(v, n) + unit for v in values]
    kw = {"x": values, "y": labels, "orientation": "h"} if horizontal else {"x": labels,
                                                                            "y": values}
    fig = go.Figure(go.Bar(**kw, text=t, textposition="outside", cliponaxis=False,
                            marker={"color": color, "cornerradius": 4},
                            textfont={"size": 20, "color": INK}))
    # pas de grille le long des catégories
    fig.update_layout(meta="h" if horizontal else "v")
    return fig


def charts():
    figs = {}
    last = "(SELECT max(ts) FROM sensor_reading)"
    day = query("SELECT max(ts) AS d FROM sensor_reading")["d"][0]
    until = f"{day:%d/%m/%Y}"

    p = query(f"""SELECT d.name, s.latitude, s.longitude, avg(r.value) AS pm25
        FROM sensor_reading r JOIN sensor s USING (sensor_id) JOIN district d USING (district_id)
        WHERE s.type_code = 'air_quality' AND r.ts > {last} - INTERVAL '7 days'
        GROUP BY d.name, s.sensor_id""")
    fig = px.density_map(p, lat="latitude", lon="longitude", z="pm25", radius=85, opacity=0.85,
                         range_color=(0, 30),  # à partir de 0 : aucune zone ne disparaît
                         color_continuous_scale="YlOrRd")
    style(fig, "Carte thermique de la pollution",
          f"PM2.5 moyen de chaque capteur d'air (points), 7 jours jusqu'au {until}", height=MAP_H,
          l=25, r=25, b=25)
    fig.add_trace(go.Scattermap(lat=p["latitude"], lon=p["longitude"], mode="markers", below="",
                                marker={"size": 8, "color": INK}, showlegend=False))
    # La couleur mélange les capteurs voisins : la vraie moyenne est écrite à côté de la zone.
    zones = query(f"""SELECT d.name, d.latitude, d.longitude, avg(r.value) AS pm25
        FROM sensor_reading r JOIN sensor s USING (sensor_id) JOIN district d USING (district_id)
        WHERE s.type_code = 'air_quality' AND r.ts > {last} - INTERVAL '7 days'
        GROUP BY d.district_id""")
    fig.update_layout(map=MAP, meta=[
        {"lon": z.longitude, "lat": z.latitude, "name": z.name, "value": f"{fr(z.pm25)} µg/m³",
         "east": z.name in ("Sousse Medina", "Sidi Abdelhamid")} for z in zones.itertuples()],
        coloraxis_colorbar={"title": "Intensité", "thickness": 22, "tickvals": [1, 29],
                            "ticktext": ["faible", "forte"]})
    figs["06_carte_thermique_pollution"] = fig

    h = query(f"""SELECT d.name, extract(hour FROM r.ts)::int AS hour, avg(r.value) AS pm25
        FROM sensor_reading r JOIN sensor s USING (sensor_id) JOIN district d USING (district_id)
        WHERE s.type_code = 'air_quality' AND r.ts > {last} - INTERVAL '7 days'
        GROUP BY 1, 2""").pivot(index="name", columns="hour", values="pm25")
    h = h.loc[h.mean(axis=1).sort_values().index]
    fig = go.Figure(go.Heatmap(z=h.values, x=list(h.columns), y=list(h.index), xgap=2, ygap=2,
                               colorscale="YlOrRd",
                               colorbar={"title": "µg/m³", "thickness": 22}))
    style(fig, "PM2.5 moyen selon l'heure de la journée",
          f"Moyenne par arrondissement, 7 jours jusqu'au {until}", "Heure (Tunis)", l=190)
    fig.update_xaxes(tickvals=list(range(0, 24, 2)), ticktext=[f"{i} h" for i in range(0, 24, 2)],
                     showgrid=False)
    fig.update_yaxes(showgrid=False)
    figs["07_pm25_par_heure"] = fig

    q = query("SELECT * FROM q1_polluted_zones").astype({"avg_pm25": float}).iloc[::-1]
    fig = bars(q["district"], q["avg_pm25"], horizontal=True)
    style(fig, "Zones les plus polluées sur les dernières 24 heures",
          f"PM2.5 moyen, jusqu'au {day:%d/%m/%Y à %H h}", "PM2.5 moyen (µg/m³)", l=190, t=145)
    fig.update_traces(textposition="inside", insidetextanchor="start", textfont_color="#fff",
                      textangle=0)
    fig.add_vline(x=15, line={"color": GREY, "width": 2, "dash": "6px,4px"},
                  annotation={"text": "Seuil OMS sur 24 h : 15", "font": {"size": 18,
                              "color": GREY}, "yanchor": "bottom", "y": 1.0, "x": 15,
                              "xanchor": "center"})
    fig.update_xaxes(range=[0, 32])
    figs["08_zones_les_plus_polluees"] = fig

    q = query("SELECT * FROM q2_sensor_availability").iloc[::-1]
    fig = bars(q["district"], q["availability_pct"].astype(float), unit=" %", horizontal=True)
    style(fig, "Disponibilité des capteurs par arrondissement",
          "Part des capteurs actifs, sur 6 capteurs par arrondissement",
          "Capteurs actifs (%)", l=190)
    fig.update_xaxes(range=[0, 112], tickvals=[0, 20, 40, 60, 80, 100])
    figs["09_disponibilite_capteurs"] = fig

    q = query("""SELECT extract(hour FROM r.ts)::int AS hour, s.type_code, avg(r.value) AS v
        FROM sensor_reading r JOIN sensor s USING (sensor_id)
        WHERE s.type_code IN ('traffic', 'air_quality') GROUP BY 1, 2""").pivot(
        index="hour", columns="type_code", values="v")
    q = 100 * q / q.max()
    fig = go.Figure()
    for col, name, c in (("traffic", "Trafic", BLUE), ("air_quality", "PM2.5", ORANGE)):
        fig.add_trace(go.Scatter(x=q.index, y=q[col], name=name, mode="lines+markers",
                                 line={"color": c, "width": 3}, marker={"size": 9}))
    style(fig, "Trafic et pollution au cours d'une journée moyenne",
          "Toute la ville, 60 jours ; 100 = heure la plus forte de chaque série",
          "Heure (Tunis)", "Indice (maximum = 100)")
    fig.update_layout(legend={"orientation": "h", "x": 1, "xanchor": "right", "y": 1.09,
                              "font": {"size": 20}})
    fig.update_xaxes(tickvals=list(range(0, 24, 2)), ticktext=[f"{i} h" for i in range(0, 24, 2)],
                     showgrid=False)
    fig.update_yaxes(range=[0, 105])
    figs["10_trafic_et_pollution"] = fig

    q = query("SELECT * FROM a1_traffic_pollution_lag").astype(float)
    fig = bars([f"{int(i)} h" for i in q["lag_hours"]], q["correlation"], 2,
               color=[BLUE if v == q["correlation"].max() else "#9dc8f7"
                      for v in q["correlation"]])
    style(fig, "Corrélation entre le trafic et la pollution selon le décalage",
          "Coefficient de Pearson ; 1 = lien parfait, 0 = aucun lien linéaire",
          "Décalage entre le trafic et la mesure de PM2.5", "Corrélation")
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(range=[0, 1.05], tickformat=".1f")
    figs["11_correlation_trafic_pollution"] = fig

    a = query("""SELECT * FROM a2_sensor_anomalies WHERE type_code = 'air_quality'
                 ORDER BY z_score DESC, ts LIMIT 1""").iloc[0]
    q = query("""SELECT * FROM (SELECT ts, value, avg(value) OVER
                   (PARTITION BY extract(hour FROM ts)) AS usual
                 FROM sensor_reading WHERE sensor_id = %s) x
                 WHERE ts BETWEEN %s::timestamptz - INTERVAL '36 hours'
                              AND %s::timestamptz + INTERVAL '36 hours' ORDER BY ts""",
              (a.sensor_id, a.ts, a.ts))
    local = q["ts"].dt.tz_localize(None)
    fig = go.Figure([
        go.Scatter(x=local, y=q["usual"], name="Moyenne habituelle à la même heure",
                   line={"color": "#9a9a9a", "width": 2.5}),
        go.Scatter(x=local, y=q["value"], name="Valeur mesurée",
                   line={"color": BLUE, "width": 3})])
    at = a.ts.replace(tzinfo=None)
    fig.add_trace(go.Scatter(x=[at], y=[float(a.value)], mode="markers", showlegend=False,
                             marker={"size": 16, "color": "#dc3c3d",
                                     "line": {"color": "#fff", "width": 2}}))
    fig.add_annotation(x=at, y=float(a.value), ax=95, ay=-28, showarrow=True, arrowcolor=GREY,
                       xanchor="left", font={"size": 19},
                       text=f"Anomalie : {fr(float(a.value))} µg/m³ (z = {fr(float(a.z_score))})")
    style(fig, "Exemple de mesure anormale détectée",
          f"Capteur de qualité de l'air, {a.district}", None, "PM2.5 (µg/m³)", t=150)
    fig.update_layout(legend={"orientation": "h", "x": 0, "y": 1.1, "font": {"size": 19}})
    fig.update_xaxes(tickformat="%d/%m<br>%H h", dtick=12 * 3600 * 1000, showgrid=False)
    fig.update_yaxes(rangemode="tozero", range=[0, 1.18 * float(a.value)])
    figs["12_exemple_anomalie"] = fig

    q = query("""SELECT nature, count(*) AS n, avg(cost_tnd)::float AS cost FROM intervention
                 GROUP BY 1 ORDER BY cost""")
    fr_nature = {"predictive": "Prédictive", "corrective": "Corrective", "curative": "Curative"}
    fig = bars([f"{fr_nature[r.nature]}<br><span style='color:{GREY}'>{r.n} interventions</span>"
                for r in q.itertuples()], q["cost"], 0, " TND")
    style(fig, "Coût moyen d'une intervention selon sa nature",
          "180 interventions sur les 90 derniers jours", None, "Coût moyen (TND)")
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(range=[0, 1200], tickformat=",")
    figs["13_cout_interventions"] = fig

    q = query("SELECT * FROM q3_engaged_citizens LIMIT 10").iloc[::-1]
    fig = bars([f"{r.name_} (n° {r.citizen_id})" for r in q.rename(columns={"name": "name_"})
                .itertuples()], q["engagement_score"].astype(float), horizontal=True)
    style(fig, "Les 10 citoyens les plus engagés",
          "Score d'engagement écologique sur 100, personnes fictives", "Score", l=260)
    fig.update_xaxes(range=[0, 104])
    figs["14_citoyens_engages"] = fig

    q = query("""SELECT DISTINCT ON (license_plate) license_plate, vehicle_type, latitude,
                 longitude FROM vehicle_position JOIN vehicle USING (license_plate)
                 ORDER BY license_plate, ts DESC""")
    fig = go.Figure()
    for kind, name, c in (("shuttle", "Navette", BLUE), ("waste_truck", "Camion-benne", ORANGE),
                          ("sweeper", "Balayeuse", AQUA)):
        s = q[q["vehicle_type"] == kind]
        for size, color, show in ((22, "#ffffff", False), (17, c, True)):
            fig.add_trace(go.Scattermap(lat=s["latitude"], lon=s["longitude"], mode="markers",
                                        marker={"size": size, "color": color},
                                        name=f"{name} ({len(s)})", showlegend=show))
    style(fig, "Dernière position connue des véhicules autonomes",
          f"{len(q)} véhicules, données jusqu'au {until}", height=MAP_H, l=25, r=25, b=25)
    fig.update_layout(map=MAP, legend={"x": 0.985, "xanchor": "right", "y": 0.98,
                      "bgcolor": "#ffffff", "font": {"size": 20}, "itemsizing": "constant"})
    figs["15_positions_vehicules"] = fig

    q = query("SELECT * FROM q5_top_trips LIMIT 10").iloc[::-1]
    fig = bars([f"{r.license_plate}, {r.started_at:%d/%m %H:%M}<br>{r.origin} → {r.destination}"
                for r in q.itertuples()], q["co2_saved_kg"].astype(float), 2, horizontal=True)
    style(fig, "Les 10 trajets qui économisent le plus de CO₂",
          "Par rapport à un véhicule thermique, 30 derniers jours", "CO₂ économisé (kg)",
          height=850, l=300)
    fig.update_yaxes(tickfont_size=17)
    fig.update_xaxes(range=[0, 3.5])
    figs["16_trajets_co2"] = fig

    q = query("""SELECT energy, count(*) AS n, avg(co2_saved_kg)::float AS v
                 FROM trip JOIN vehicle USING (license_plate) GROUP BY 1 ORDER BY v DESC""")
    fr_energy = {"electric": "Électrique", "hybrid": "Hybride", "hydrogen": "Hydrogène"}
    fig = bars([f"{fr_energy[r.energy]}<br><span style='color:{GREY}'>{r.n} trajets</span>"
                for r in q.itertuples()], q["v"], 2, " kg")
    style(fig, "CO₂ économisé par trajet selon l'énergie du véhicule",
          "Moyenne par trajet, 30 derniers jours", None, "CO₂ économisé (kg par trajet)")
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(range=[0, 1.5], tickformat=".1f")
    figs["17_co2_par_energie"] = fig

    b = json.loads((Path(__file__).parent / "mesures.json").read_text())
    fig = bars(["Avec l'index", "Sans index"], [b["q1_polluted_zones"], b["q1_noindex"]], 2,
               " ms", horizontal=True)
    style(fig, "Effet de l'index sur la requête Q1 (zones polluées)",
          "Temps d'exécution, meilleur de 9 essais, 51 428 mesures", "Temps (ms)",
          height=420, l=170)
    fig.update_xaxes(range=[0, 7])
    figs["18_performance_index"] = fig
    return figs


def benchmark():
    """Temps des vues, avec puis sans l'index (la suppression est annulée)."""
    views = ["q1_polluted_zones", "q2_sensor_availability", "q3_engaged_citizens",
             "q4_predictive_savings", "q5_top_trips", "a1_traffic_pollution_lag",
             "a2_sensor_anomalies"]
    with connect() as conn:
        def best(view):
            sql = f"EXPLAIN (ANALYZE, FORMAT JSON) SELECT * FROM {view}"
            return min(conn.execute(sql).fetchone()[0][0]["Execution Time"] for _ in range(9))
        result = {v: best(v) for v in views}
        conn.execute("DROP INDEX idx_reading_ts")
        result["q1_noindex"] = best(views[0])
        conn.rollback()
    (Path(__file__).parent / "mesures.json").write_text(json.dumps(result, indent=1))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    os.chdir(ROOT)
    if "--mesures" in sys.argv:
        benchmark()
    from src.etl import TABLES, extract, transform
    clean, rejects = transform(extract())
    diagrams = {
        "01_architecture": architecture(), "02_diagramme_entite_association": erd(),
        "03_dependances_fonctionnelles": dependencies(), "04_decomposition_bcnf": bcnf(),
        "05_etapes_etl": etl(sum(len(clean[t]) for t in TABLES), len(rejects)),
    }
    figures = charts()
    wanted = [a for a in sys.argv[1:] if not a.startswith("--")]  # ex. : 06 15
    def keep(name):
        return not wanted or name[:2] in wanted

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="msedge")
        page = browser.new_page(device_scale_factor=2.5)
        for name, (w, h, code) in diagrams.items():
            if keep(name):
                page.set_viewport_size({"width": w, "height": h})
                page.set_content(f"<body style='margin:0'>{code}</body>")
                page.screenshot(path=OUT / f"{name}.png")
        page.close()
        for name, fig in figures.items():
            if not keep(name):
                continue
            is_map = "map" in fig.to_dict()["layout"]
            page = browser.new_page(device_scale_factor=2 if is_map else 3,
                                    viewport={"width": W, "height": fig.layout.height})
            # une vraie origine http est nécessaire pour charger le fond de carte
            page.route("http://localhost/figure", lambda route: route.fulfill(
                content_type="text/html", body="<body style='margin:0'><div id='g'></div></body>"))
            page.goto("http://localhost/figure")
            page.add_script_tag(content=get_plotlyjs())
            page.evaluate("f => { Plotly.newPlot('g', f.data, f.layout, "
                          "{displayModeBar: false}); }", json.loads(fig.to_json()))
            if is_map:
                page.wait_for_function("document.getElementById('g')._fullLayout?.map?._subplot"
                                       "?.map?.loaded()", timeout=25000)
                page.evaluate(MAP_LABELS)
            page.wait_for_timeout(2500 if is_map else 400)
            page.screenshot(path=OUT / f"{name}.png")
            page.close()
        browser.close()
    print(len(diagrams) + len(figures), "figures dans", OUT)
