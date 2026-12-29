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
# Coastal Civic Console palette (shared with dashboard.py & Typst reports)
MARINE = "#164E63"
TEAL = "#0F766E"
AMBER = "#B45309"
SLATE = "#64748B"
SLATE_LIGHT = "#94A3B8"
INK = "#14212B"
GREY = "#4A5A67"
GRID = "#E2E8F0"
AXIS = "#CBD5DC"
SURFACE = "#F6F8F9"
MARINE_SOFT = "#EEF3F5"
TEAL_SOFT = "#E6F4F1"
AMBER_SOFT = "#FDF4E7"
STROKE = "#3E5666"
WHO_EXCEED = "#B91C1C"  # true WHO threshold exceedances / anomalies only
# Warm sand -> amber -> brick crimson sequential scale (matches dashboard config.toml)
PM25_SCALE = [
    [0.00, "#FAF8F0"],
    [0.22, "#F5DF98"],
    [0.48, "#EEAF45"],
    [0.74, "#D45F24"],
    [1.00, "#8B1E1E"],
]
W, H = 1200, 675
MAP = {"style": "carto-positron", "center": {"lat": 35.848, "lon": 10.61}, "zoom": 11.1}
MAP_H = 900
# Écrit les étiquettes de layout.meta par-dessus la carte, à côté de chaque zone.
MAP_LABELS = """() => {
  const g = document.getElementById('g'), sub = g._fullLayout.map._subplot;
  const box = sub.div.getBoundingClientRect();
  for (const d of g.layout.meta || []) {
    const at = sub.map.project([d.lon, d.lat]), e = document.createElement('div');
    e.innerHTML = `<div style="font-weight:600;color:#14212B">${d.name}</div>`
      + `<div style="color:#4A5A67;font-size:17px">${d.value}</div>`;
    e.style = `position:absolute;top:${box.top + at.y - 26}px;font:18px/23px Segoe UI, Arial;`
      + `background:#FFFFFF;border:1px solid #CBD5DC;border-radius:4px;`
      + `padding:3px 9px;box-shadow:0 1px 3px rgba(20,33,43,0.10);`
      + (d.east ? `left:${box.left + at.x + 78}px`
                : `text-align:right;right:${innerWidth - box.left - at.x + 78}px`);
    document.body.appendChild(e);
  }
}"""

# --- Schémas (SVG) ----------------------------------------------------------------


def text(x, y, s, size=19, color=INK, weight=400, anchor="start", extra=""):
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{weight}" '
            f'text-anchor="{anchor}" {extra}>{escape(s)}</text>')


def rect(x, y, w, h, fill="#fff", stroke=STROKE, r=6, sw=1.5):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="{sw}"/>')


def line(points, arrow=False, dash=False, stroke=STROKE):
    p = " ".join(f"{x},{y}" for x, y in points)
    return (f'<polyline points="{p}" fill="none" stroke="{stroke}" stroke-width="1.9" '
            f'{"marker-end=\"url(#a)\"" if arrow else ""} '
            f'{"stroke-dasharray=\"7 5\"" if dash else ""}/>')


def svg(w, h, title, body):
    return w, h, (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'font-family="{FONT}"><defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" '
        f'markerWidth="8" markerHeight="8" orient="auto"><path d="M0 0L10 5L0 10z" '
        f'fill="{STROKE}"/></marker></defs><rect width="100%" height="100%" fill="#fff"/>'
        f'<rect x="40" y="24" width="5" height="30" rx="2" fill="{MARINE}"/>'
        + text(56, 48, title, 27, color=INK, weight=600)
        + f'<line x1="40" y1="66" x2="{w - 40}" y2="66" stroke="{GRID}" stroke-width="1.5"/>'
        + "".join(body) + "</svg>")


def box(x, y, w, h, title, lines, fill=SURFACE, stroke=AXIS, tsize=22, lsize=18,
        tcolor=INK):
    y0 = y + (h - 48 - 26 * len(lines)) / 2  # texte centré en hauteur
    out = [rect(x, y, w, h, fill, stroke, sw=1.5),
           text(x + w / 2, y0 + 28, title, tsize, color=tcolor, weight=600, anchor="middle")]
    out += [text(x + w / 2, y0 + 60 + 26 * i, s, lsize, GREY, anchor="middle")
            for i, s in enumerate(lines)]
    return "".join(out)


def architecture():
    b = [
        box(40, 110, 290, 190, "1. Préparation", ["données réelles", "+ données simulées", "",
                                                  "src/generate_data.py"],
            fill=SURFACE, stroke=AXIS),
        box(40, 380, 290, 120, "Sources réelles", ["Open-Meteo, OpenStreetMap",
                                                   "src/fetch_real_data.py"],
            fill=TEAL_SOFT, stroke=TEAL, tcolor=TEAL),
        line([(185, 380), (185, 304)], True, stroke=TEAL),
        box(440, 110, 290, 190, "2. ETL", ["pandas (nettoyage)", "psycopg 3 (COPY)",
                                           "", "src/etl.py"],
            fill=SURFACE, stroke=AXIS),
        rect(840, 82, 330, 438, SURFACE, AXIS, sw=1.4),
        text(1005, 112, "Docker Compose", 17, MARINE, 600, "middle"),
        box(865, 130, 280, 190, "3. PostgreSQL 17", ["15 tables, contraintes",
            "1 règle par trigger, 1 index", "", "sql/01_tables.sql"],
            fill=MARINE_SOFT, stroke=MARINE, tcolor=MARINE),
        box(865, 380, 280, 120, "7 vues SQL", ["q1 à q5, a1, a2", "sql/02_views.sql"],
            fill=MARINE_SOFT, stroke=MARINE, tcolor=MARINE),
        box(1280, 110, 290, 190, "4. Tableau de bord", ["Streamlit", "Plotly, ECharts", "",
                                                        "dashboard.py"],
            fill=SURFACE, stroke=AXIS),
        box(1280, 345, 290, 175, "5. Rapport quotidien", ["Python, fichier Markdown", "",
                                                          "src/daily_report.py"],
            fill=SURFACE, stroke=AXIS),
        line([(330, 205), (436, 205)], True), text(383, 192, "CSV", 18, GREY, anchor="middle"),
        line([(730, 205), (861, 205)], True), text(783, 192, "COPY", 18, GREY, anchor="middle"),
        line([(1005, 320), (1005, 376)], True),
        line([(1170, 440), (1225, 440), (1225, 205), (1276, 205)], True),
        line([(1225, 440), (1276, 440)], True), text(1198, 428, "SQL", 18, GREY, anchor="middle"),
        line([(585, 300), (585, 376)], True, True, stroke=AMBER),
        box(440, 380, 290, 120, "Lignes rejetées", ["avec le motif du rejet",
                                                    "data/rejects.csv"],
            fill=AMBER_SOFT, stroke=AMBER, tcolor=AMBER),
        rect(40, 580, 1530, 74, SURFACE, AXIS, sw=1.2),
        text(805, 625, "Outils de développement :  uv (dépendances)  ·  pytest (tests)  ·  "
             "Ruff (qualité du code)  ·  python-dotenv (configuration)  ·  Git (versions)",
             19, color=GREY, anchor="middle"),
    ]
    return svg(1610, 690, "Architecture de la plateforme Neo-Sousse 2030", b)


ENGLISH = {  # version anglaise du schéma d'architecture, pour guide_en.typ
    "Architecture de la plateforme Neo-Sousse 2030": "Neo-Sousse 2030 architecture",
    "1. Préparation": "1. Preparation", "données réelles": "real data",
    "+ données simulées": "+ simulated data", "Sources réelles": "Real sources",
    "pandas (nettoyage)": "pandas (cleaning)",
    "15 tables, contraintes": "15 tables, constraints",
    "1 règle par trigger, 1 index": "1 trigger rule, 1 index", "7 vues SQL": "7 SQL views",
    "q1 à q5, a1, a2": "q1 to q5, a1, a2", "4. Tableau de bord": "4. Dashboard",
    "5. Rapport quotidien": "5. Daily report", "Python, fichier Markdown": "Python, Markdown file",
    "Lignes rejetées": "Rejected rows", "avec le motif du rejet": "with the reason",
    "Outils de développement :": "Development tools:", "(dépendances)": "(packages)",
    "(qualité du code)": "(code quality)",
}


def architecture_en():
    w, h, code = architecture()
    for french, english in ENGLISH.items():
        assert french in code, french
        code = code.replace(french, english)
    return w, h, code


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
        out.append(rect(cx - w / 2, cy - h / 2, w, h, AMBER_SOFT, AMBER, 19, sw=1.4))
        out.append(text(cx, cy + (0 if sub else 6), s, 19, color=INK, anchor="middle"))
        if sub:
            out.append(text(cx, cy + 21, sub, 17, GREY, anchor="middle",
                            extra='font-style="italic"'))

    def card(cx, cy, s, anchor="middle"):
        out.append(text(cx, cy, s, 18, AMBER, 600, anchor))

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
            out.append(rect(X - 5, Y - 5, EW + 10, h + 10, "#fff", stroke=STROKE, r=9, sw=1.3))
        out.append(rect(X, Y, EW, h, "#fff", stroke=MARINE if not weak else STROKE, sw=1.5))
        out.append(f'<path d="M{X} {Y + EH}V{Y + 6}a6 6 0 0 1 6 -6H{X + EW - 6}a6 6 0 0 1 6 6'
                   f'V{Y + EH}z" fill="{MARINE_SOFT}" stroke="{MARINE if not weak else STROKE}"'
                   f' stroke-width="1.5"/>')
        out.append(text(X + 12, Y + 28, name, 19, color=MARINE, weight=700))
        out.append(text(X + EW - 10, Y + 28, table, 16, GREY, anchor="end"))
        for i, a in enumerate(attrs):
            key = i < nkey
            out.append(text(X + 14, Y + EH + 25 + LH * i, a, 19, color=INK,
                            weight=600 if key else 400,
                            extra='text-decoration="underline"' if key else ""))
    X, Y = 1140, 95
    out += [rect(X, Y, 840, 190, SURFACE, AXIS, sw=1.2),
            text(X + 20, Y + 32, "Légende", 20, color=MARINE, weight=600),
            text(X + 20, Y + 66, "clé", 19, color=INK, weight=600,
                 extra='text-decoration="underline"'),
            text(X + 110, Y + 66, "identifiant de l'entité", 19),
            rect(X + 20, Y + 82, 62, 28, "#fff", STROKE),
            rect(X + 24, Y + 86, 54, 20, "#fff", STROKE),
            text(X + 110, Y + 103, "entité faible : identifiée avec l'entité dont elle dépend", 19),
            text(X + 20, Y + 138, "(min,max)", 18, AMBER, 600),
            text(X + 110, Y + 138, "nombre de participations de l'entité la plus proche", 19),
            text(X + 20, Y + 170, "Texte gris à droite du nom : table SQL (si le nom diffère).",
                 19, color=GREY)]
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
            out += [rect(x0, y, kw, h, MARINE_SOFT, MARINE, sw=1.4),
                    text(x0 + kw / 2, y + h / 2 + 6, key, 19, color=MARINE, weight=600,
                         anchor="middle"),
                    line([(x0 + kw, y + h / 2), (x0 + kw + 76, y + h / 2)], True),
                    rect(x0 + kw + 80, y, vw, h, "#fff", AXIS, sw=1.4)]
            out += [text(x0 + kw + 94, y + 29 + 27 * i, d, 19, color=INK)
                    for i, d in enumerate(deps)]
            y += h + 20
    out += [rect(850, 775, 750, 100, SURFACE, AXIS, sw=1.2),
            text(870, 808, "Boîte marine : partie gauche (clé candidate). Flèche : « détermine ».",
                 19, color=INK),
            text(870, 836, "citizen_mobility et participation n'ont aucune dépendance non", 19,
                 color=GREY),
            text(870, 862, "triviale : tous leurs attributs forment la clé.", 19, color=GREY)]
    return svg(1640, 910, "Dépendances fonctionnelles de chaque relation", out)


def bcnf():
    b = [
        box(420, 85, 760, 105, "R (sensor_id, ts, value, type_code, measure, unit)",
            ["clé : (sensor_id, ts), pas en BCNF"], AMBER_SOFT, AMBER, 23, 19, tcolor=AMBER),
        line([(620, 190), (300, 286)], True), line([(980, 190), (1130, 286)], True),
        text(800, 246, "Étape 1 : type_code → measure, unit", 20, color=INK, weight=600,
             anchor="middle"),
        box(60, 290, 480, 105, "R1 (type_code, measure, unit)", ["table sensor_type, en BCNF"],
            TEAL_SOFT, TEAL, 22, 19, tcolor=TEAL),
        box(860, 290, 540, 105, "R' (sensor_id, ts, value, type_code)", ["pas encore en BCNF"],
            AMBER_SOFT, AMBER, 22, 19, tcolor=AMBER),
        line([(1000, 395), (800, 491)], True), line([(1260, 395), (1340, 491)], True),
        text(1120, 451, "Étape 2 : sensor_id → type_code", 20, color=INK, weight=600,
             anchor="middle"),
        box(560, 495, 430, 105, "R2 (sensor_id, type_code)", ["table sensor, en BCNF"],
            TEAL_SOFT, TEAL, 22, 19, tcolor=TEAL),
        box(1130, 495, 430, 105, "R3 (sensor_id, ts, value)", ["table sensor_reading, en BCNF"],
            TEAL_SOFT, TEAL, 22, 19, tcolor=TEAL),
    ]
    return svg(1610, 640, "Décomposition en BCNF de la relation des mesures", b)


def etl(loaded, rejected):
    f = lambda n: f"{n:,}".replace(",", " ")  # noqa: E731
    b = [
        box(40, 100, 310, 200, "Extraction", ["pandas.read_csv", "15 fichiers CSV",
                                              f"{f(loaded + rejected)} lignes lues"],
            SURFACE, AXIS),
        box(470, 100, 480, 200, "Transformation", ["doublons, capteurs inconnus", "valeurs "
            "manquantes ou négatives", "interventions sans validateur", "e-mails en minuscules"],
            SURFACE, AXIS),
        box(1070, 100, 430, 200, "Chargement", ["une seule transaction", "TRUNCATE puis COPY",
                                                "ANALYZE", f"{f(loaded)} lignes chargées"],
            MARINE_SOFT, MARINE, tcolor=MARINE),
        line([(350, 200), (466, 200)], True), line([(950, 200), (1066, 200)], True),
        line([(710, 300), (710, 386)], True, True, stroke=AMBER),
        box(470, 390, 480, 105, "Rejets", [f"{rejected} lignes, data/rejects.csv"],
            AMBER_SOFT, AMBER, tcolor=AMBER),
        line([(1285, 300), (1285, 386)], True, True, stroke=SLATE),
        box(1070, 390, 430, 105, "En cas d'erreur", ["les anciennes données sont gardées"],
            SURFACE, AXIS),
    ]
    return svg(1540, 530, "Étapes du traitement ETL", b)


AIR = "PM2.5 : CAMS (Copernicus), via Open-Meteo.com, CC BY 4.0"
CO2 = ("CO₂ : gouvernement britannique 2026, Ember / Our World in Data, AIE, Toyota ; "
       "routes : © OpenStreetMap, OSRM ; trajets simulés")
SOURCES = {  # écrite en bas de chaque graphique
    "06": AIR + " ; positions : © OpenStreetMap", "07": AIR, "08": AIR + " ; seuil : OMS 2021",
    "09": "données simulées par le projet", "10": AIR + " ; trafic : simulé",
    "11": AIR + " ; trafic : simulé", "12": AIR, "13": "données simulées par le projet",
    "14": "données simulées par le projet, personnes fictives",
    "15": "trajets simulés ; arrondissements et routes : © OpenStreetMap, OSRM",
    "16": CO2, "17": CO2, "18": "mesures de temps faites par le projet (EXPLAIN ANALYZE)",
    "19": AIR + " ; seuil : OMS 2021",
}


def add_source(fig, source):
    """Agrandit la figure et écrit la source en bas à gauche."""
    margin, height = fig.layout.margin, fig.layout.height + 36
    bottom = margin.b + 36
    fig.update_layout(height=height, margin_b=bottom, title_y=1 - 30 / height)
    fig.add_annotation(text=f"Source : {source}", showarrow=False, xref="paper", yref="paper",
                       x=0, y=0, xanchor="left", yanchor="bottom", xshift=24 - margin.l,
                       yshift=8 - bottom, font={"size": 16, "color": GREY})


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


def bars(labels, values, n=1, unit="", horizontal=False, color=MARINE):
    t = [fr(v, n) + unit for v in values]
    kw = {"x": values, "y": labels, "orientation": "h"} if horizontal else {"x": labels,
                                                                            "y": values}
    fig = go.Figure(go.Bar(**kw, text=t, textposition="outside", cliponaxis=False,
                            marker={"color": color, "cornerradius": 3},
                            textfont={"size": 19, "color": INK}))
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
    fig = px.density_map(p, lat="latitude", lon="longitude", z="pm25", radius=85, opacity=0.86,
                         range_color=(0, 12),  # à partir de 0 : aucune zone ne disparaît
                         color_continuous_scale=PM25_SCALE)
    style(fig, "Carte thermique de la pollution",
          f"PM2.5 moyen de chaque arrondissement (points), 7 jours jusqu'au {until}", height=MAP_H,
          l=25, r=25, b=25)
    fig.add_trace(go.Scattermap(lat=p["latitude"], lon=p["longitude"], mode="markers", below="",
                                marker={"size": 11, "color": "#FFFFFF"}, showlegend=False))
    fig.add_trace(go.Scattermap(lat=p["latitude"], lon=p["longitude"], mode="markers", below="",
                                marker={"size": 7, "color": INK}, showlegend=False))
    # La couleur mélange les capteurs voisins : la vraie moyenne est écrite à côté de la zone.
    zones = query(f"""SELECT d.name, d.latitude, d.longitude, avg(r.value) AS pm25
        FROM sensor_reading r JOIN sensor s USING (sensor_id) JOIN district d USING (district_id)
        WHERE s.type_code = 'air_quality' AND r.ts > {last} - INTERVAL '7 days'
        GROUP BY d.district_id""")
    fig.update_layout(map=MAP, meta=[
        {"lon": z.longitude, "lat": z.latitude, "name": z.name, "value": f"{fr(z.pm25)} µg/m³",
         "east": z.name in ("Sousse Medina", "Sidi Abdelhamid")} for z in zones.itertuples()],
        coloraxis_colorbar={"title": {"text": "µg/m³", "font": {"size": 18, "color": INK}},
                            "thickness": 18, "tickvals": [0.4, 6.0, 11.6],
                            "ticktext": ["faible (0)", "6", "forte (12)"],
                            "tickfont": {"size": 16, "color": GREY},
                            "outlinecolor": AXIS, "outlinewidth": 1})
    figs["06_carte_thermique_pollution"] = fig

    h = query(f"""SELECT d.name, extract(hour FROM r.ts)::int AS hour, avg(r.value) AS pm25
        FROM sensor_reading r JOIN sensor s USING (sensor_id) JOIN district d USING (district_id)
        WHERE s.type_code = 'air_quality' AND r.ts > {last} - INTERVAL '7 days'
        GROUP BY 1, 2""").pivot(index="name", columns="hour", values="pm25")
    h = h.loc[h.mean(axis=1).sort_values().index]
    fig = go.Figure(go.Heatmap(z=h.values, x=list(h.columns), y=list(h.index), xgap=2, ygap=2,
                               colorscale=PM25_SCALE,
                               colorbar={"title": {"text": "µg/m³", "font": {"size": 18,
                                         "color": INK}}, "thickness": 18,
                                         "tickfont": {"size": 16, "color": GREY},
                                         "outlinecolor": AXIS, "outlinewidth": 1}))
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
    fig.add_vline(x=15, line={"color": AMBER, "width": 2, "dash": "6px,4px"},
                  annotation={"text": "Seuil OMS sur 24 h : 15", "font": {"size": 17,
                              "color": AMBER}, "yanchor": "bottom", "y": 1.0, "x": 15,
                              "xanchor": "center"})
    fig.update_xaxes(range=[0, 17])
    figs["08_zones_les_plus_polluees"] = fig

    q = query("SELECT * FROM q2_sensor_availability").iloc[::-1]
    fig = bars(q["district"], q["availability_pct"].astype(float), unit=" %", horizontal=True)
    style(fig, "Disponibilité des capteurs par arrondissement",
          "Part des capteurs actifs, sur 5 capteurs par arrondissement",
          "Capteurs actifs (%)", l=190)
    fig.update_xaxes(range=[0, 112], tickvals=[0, 20, 40, 60, 80, 100])
    figs["09_disponibilite_capteurs"] = fig

    q = query("""SELECT extract(hour FROM r.ts)::int AS hour, s.type_code, avg(r.value) AS v
        FROM sensor_reading r JOIN sensor s USING (sensor_id)
        WHERE s.type_code IN ('traffic', 'air_quality') GROUP BY 1, 2""").pivot(
        index="hour", columns="type_code", values="v")
    q = 100 * q / q.max()
    fig = go.Figure()
    for col, name, c in (("traffic", "Trafic", MARINE), ("air_quality", "PM2.5", AMBER)):
        fig.add_trace(go.Scatter(x=q.index, y=q[col], name=name, mode="lines+markers",
                                 line={"color": c, "width": 3}, marker={"size": 8.5}))
    style(fig, "Trafic et pollution au cours d'une journée moyenne",
          "60 jours ; trafic simulé, PM2.5 réel ; 100 = heure la plus forte de chaque série",
          "Heure (Tunis)", "Indice (maximum = 100)")
    fig.update_layout(legend={"orientation": "h", "x": 1, "xanchor": "right", "y": 1.09,
                              "font": {"size": 20}})
    fig.update_xaxes(tickvals=list(range(0, 24, 2)), ticktext=[f"{i} h" for i in range(0, 24, 2)],
                     showgrid=False)
    fig.update_yaxes(range=[0, 105])
    figs["10_trafic_et_pollution"] = fig

    q = query("SELECT * FROM a1_traffic_pollution_lag").astype(float)
    fig = bars([f"{int(i)} h" for i in q["lag_hours"]], q["correlation"], 2,
               color=[MARINE if v == q["correlation"].max() else SLATE_LIGHT
                      for v in q["correlation"]])
    style(fig, "Corrélation entre le trafic et la pollution selon le décalage",
          "Trafic simulé, PM2.5 réel ; 1 = lien parfait, 0 = aucun lien linéaire",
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
                   line={"color": SLATE_LIGHT, "width": 2.4}),
        go.Scatter(x=local, y=q["value"], name="Valeur du jour",
                   line={"color": MARINE, "width": 3})])
    at = a.ts.replace(tzinfo=None)
    fig.add_trace(go.Scatter(x=[at], y=[float(a.value)], mode="markers", showlegend=False,
                             marker={"size": 15, "color": WHO_EXCEED,
                                     "line": {"color": "#fff", "width": 2}}))
    fig.add_annotation(x=at, y=float(a.value), ax=95, ay=-28, showarrow=True, arrowcolor=GREY,
                       xanchor="left", font={"size": 18, "color": INK},
                       text=f"Pic : {fr(float(a.value))} µg/m³ (z = {fr(float(a.z_score))})")
    style(fig, "Épisode de pollution détecté par la vue a2",
          f"PM2.5 réel (modèle CAMS), {a.district}", None, "PM2.5 (µg/m³)", t=150)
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
    for kind, name, c in (("shuttle", "Navette", MARINE), ("waste_truck", "Camion-benne", AMBER),
                          ("sweeper", "Balayeuse", TEAL)):
        s = q[q["vehicle_type"] == kind]
        for size, color, show in ((22, "#ffffff", False), (16, c, True)):
            fig.add_trace(go.Scattermap(lat=s["latitude"], lon=s["longitude"], mode="markers",
                                        marker={"size": size, "color": color},
                                        name=f"{name} ({len(s)})", showlegend=show))
    style(fig, "Dernière position connue des véhicules autonomes",
          f"{len(q)} véhicules, données jusqu'au {until}", height=MAP_H, l=25, r=25, b=25)
    fig.update_layout(map=MAP, legend={"x": 0.985, "xanchor": "right", "y": 0.98,
                      "bgcolor": "rgba(255,255,255,0.95)", "bordercolor": AXIS,
                      "borderwidth": 1, "font": {"size": 19, "color": INK},
                      "itemsizing": "constant"})
    figs["15_positions_vehicules"] = fig

    q = query("""SELECT origin, destination, max(co2_saved_kg)::float AS v FROM q5_top_trips
                 GROUP BY 1, 2 ORDER BY v DESC, origin LIMIT 10""").iloc[::-1]
    fig = bars([f"{r.origin} → {r.destination}" for r in q.itertuples()], q["v"], 2,
               horizontal=True, color=TEAL)
    style(fig, "Les 10 liaisons où un trajet économise le plus de CO₂",
          "Meilleur trajet de chaque liaison, par rapport à une voiture à essence, 30 jours",
          "CO₂ économisé (kg)", height=750, l=340)
    fig.update_xaxes(range=[0, 2.4])
    figs["16_trajets_co2"] = fig

    q = query("""SELECT energy, count(*) AS n, avg(co2_saved_kg)::float AS v
                 FROM trip JOIN vehicle USING (license_plate) GROUP BY 1 ORDER BY v DESC""")
    fr_energy = {"electric": "Électrique", "hybrid": "Hybride", "hydrogen": "Hydrogène"}
    fig = bars([f"{fr_energy[r.energy]}<br><span style='color:{GREY}'>{r.n} trajets</span>"
                for r in q.itertuples()], q["v"], 2, " kg", color=TEAL)
    style(fig, "CO₂ économisé par trajet selon l'énergie du véhicule",
          "Moyenne par trajet, 30 derniers jours", None, "CO₂ économisé (kg par trajet)")
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(range=[0, 1.3], tickformat=".1f")
    figs["17_co2_par_energie"] = fig

    b = json.loads((Path(__file__).parent / "mesures.json").read_text())
    fig = bars(["Avec l'index", "Sans index"], [b["q1_polluted_zones"], b["q1_noindex"]], 2,
               " ms", horizontal=True, color=[MARINE, SLATE_LIGHT])
    style(fig, "Effet de l'index sur la requête Q1 (zones polluées)",
          "Temps d'exécution, meilleur de 9 essais, 42 614 mesures", "Temps (ms)",
          height=420, l=170)
    fig.update_xaxes(range=[0, 5])
    figs["18_performance_index"] = fig

    q = query("""SELECT day, max(mean)::float AS v FROM (
                   SELECT r.ts::date AS day, s.district_id, avg(r.value) AS mean
                   FROM sensor_reading r JOIN sensor s USING (sensor_id)
                   WHERE s.type_code = 'air_quality'
                   GROUP BY 1, 2 HAVING count(*) = 24) x GROUP BY 1 ORDER BY 1""")
    fig = go.Figure(go.Bar(x=q["day"], y=q["v"],
                           marker={"color": [WHO_EXCEED if v > 15 else MARINE for v in q["v"]],
                                   "cornerradius": 2}))
    fig.add_hline(y=15, line={"color": AMBER, "width": 2, "dash": "6px,4px"},
                  annotation={"text": "Seuil OMS sur 24 h : 15", "x": 0, "xanchor": "left",
                              "yanchor": "bottom", "font": {"size": 17, "color": AMBER}})
    style(fig, "PM2.5 moyen de chaque jour, arrondissement le plus pollué",
          f"{len(q)} jours complets ; en rouge, les jours au-dessus du seuil", None,
          "PM2.5 moyen (µg/m³)")
    fig.update_layout(bargap=0.2)
    fig.update_xaxes(tickformat="%d/%m", dtick=7 * 24 * 3600 * 1000, showgrid=False)
    figs["19_pm25_par_jour"] = fig
    for name, fig in figs.items():
        add_source(fig, SOURCES[name[:2]])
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
        "01_architecture": architecture(), "01_architecture_en": architecture_en(),
        "02_diagramme_entite_association": erd(),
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
