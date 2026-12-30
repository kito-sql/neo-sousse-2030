// À compléter avant de rendre le rapport, puis relancer build.py
#let auteurs = "[Nom(s) de l'étudiant ou du binôme]"
#let encadrant = "[Nom de l'enseignant]"

// Coastal Civic Console design tokens (unified with dashboard.py & figures.py)
#let marine = rgb("#164E63")
#let marine-soft = rgb("#EEF3F5")
#let teal = rgb("#0F766E")
#let amber = rgb("#B45309")
#let ink = rgb("#14212B")
#let muted = rgb("#4A5A67")
#let rule = rgb("#CBD5DC")
#let rule-light = rgb("#E2E8F0")
#let surface = rgb("#F6F8F9")

#set document(title: "Neo-Sousse 2030 : rapport de projet")
#set text(font: "Segoe UI", size: 10pt, fill: ink, lang: "fr", region: "FR")
#set par(justify: true, leading: 0.68em, spacing: 0.95em)
#set page(paper: "a4", margin: (x: 2.2cm, top: 2.3cm, bottom: 2.1cm))
#show raw: set text(font: "Consolas", fill: ink)
#show raw.where(block: false): set text(size: 0.96em)
#show raw.where(block: true): it => block(width: 100%, fill: surface, inset: (x: 11pt, y: 9pt),
  radius: 3pt, stroke: (left: 2pt + marine, rest: 0.5pt + rule-light), breakable: false,
  text(size: 8.8pt, it))
#show link: set text(fill: marine)
#set heading(numbering: "1.1")
#show heading.where(level: 1): it => {
  let suite = it.has("label") and it.label == <suite>
  if not suite { pagebreak(weak: true) }  // un titre avec étiquette reste sur la page
  block(above: if suite { 2.2em } else { 0pt }, below: 1.05em, width: 100%, [
    #text(size: 17.5pt, weight: "bold", fill: marine, it)
    #v(-0.45em)
    #line(length: 100%, stroke: 0.75pt + rule)
  ])
}
#show heading.where(level: 2): it => block(above: 1.55em, below: 0.7em, sticky: true,
  text(size: 12.5pt, weight: "semibold", fill: ink, it))
#show heading.where(level: 3): it => block(above: 1.25em, below: 0.5em, sticky: true,
  text(size: 10.6pt, weight: "semibold", fill: marine, it))
#show figure.caption: it => block(width: 92%, text(size: 9pt, fill: muted, it))
#show figure.where(kind: table): set figure.caption(position: top)
#show figure: set block(above: 1.25em, below: 1.35em)
#set figure(gap: 0.75em)
#set list(indent: 0.6em, spacing: 0.6em)

#let fig(nom, legende, largeur: 100%, cadre: true) = figure(
  box(stroke: if cadre { 0.5pt + rule }, image("../graphiques/" + nom + ".png", width: largeur)),
  caption: legende, kind: image)
#let capture(nom, legende, largeur: 100%) = figure(
  box(stroke: 0.6pt + rule, image("../captures/" + nom + ".png", width: largeur)),
  caption: legende, kind: image)
#let tab(cols, legende, ..cellules, aligner: left) = figure(caption: legende, kind: table, {
  set text(size: 9.2pt); set par(justify: false, leading: 0.55em)
  table(columns: cols, align: aligner, inset: (x: 7pt, y: 6pt),
    stroke: (x, y) => (
      top: if y == 0 { 1pt + marine },
      bottom: if y == 0 { 0.75pt + rule } else { 0.5pt + rule-light }),
    fill: (x, y) => if y == 0 { marine-soft }, ..cellules) })
#let e(corps) = table.header(..corps.map(c => text(fill: marine, weight: "bold", c)))
#let note(corps) = block(width: 100%, breakable: false, inset: (left: 12pt, y: 8pt, right: 11pt),
  fill: surface, stroke: (left: 2.5pt + marine, rest: 0.5pt + rule-light),
  radius: (right: 2pt), corps)

// renvoi cliquable vers la liste des références
#let ref-n(..n) = n.pos().map(i => link(label("ref" + str(i)))[\[#i\]]).join()

// ---------------------------------------------------------------- Page de garde
#page(margin: (left: 2.5cm, right: 2.2cm, top: 2.3cm, bottom: 2.1cm),
  background: place(left + top, rect(width: 10pt, height: 100%, fill: marine)))[
  #set par(justify: false)
  #grid(columns: (1fr, auto), align: (left + top, right + top),
    {
      set par(leading: 0.5em)
      text(9.8pt, fill: muted)[
        #strong(text(fill: ink)[Université de Sousse]) \
        École Nationale d'Ingénieurs de Sousse \
        Département d'Informatique Appliquée
      ]
    },
    text(9.2pt, fill: marine, weight: "semibold")[Section IA2])

  #v(4.4cm)
  #rect(width: 48pt, height: 3pt, fill: marine)
  #v(0.8cm)
  #text(11.5pt, fill: muted, weight: "semibold")[Rapport de projet de module]
  #v(0.35cm)
  #text(35pt, weight: "bold", fill: marine, tracking: -0.02em)[Neo-Sousse 2030]
  #v(0.2cm)
  #text(15.5pt, fill: ink)[Plateforme intelligente de gestion des données urbaines]
  #v(0.75cm)
  #box(width: 82%, {
    set par(leading: 0.65em)
    text(10.5pt, fill: muted)[
      Conception relationnelle en BCNF, intégration de données publiques et simulées,
      pipeline ETL, vues analytiques PostgreSQL, tableau de bord interactif et rapport quotidien.
    ]
  })

  #v(1fr)
  #line(length: 100%, stroke: 0.75pt + rule)
  #v(0.45cm)
  #grid(columns: (0.9fr, 1.1fr), row-gutter: 14pt, column-gutter: 14pt,
    [
      #text(8.5pt, fill: muted, weight: "semibold")[Réalisé par] \
      #v(0.15em)
      #text(9.8pt, fill: ink, auteurs)
    ],
    [
      #text(8.5pt, fill: muted, weight: "semibold")[Encadré par] \
      #v(0.15em)
      #text(9.8pt, fill: ink, encadrant)
    ],
    [
      #text(8.5pt, fill: muted, weight: "semibold")[Section] \
      #v(0.15em)
      #text(9.8pt, fill: ink)[IA2]
    ],
    [
      #text(8.5pt, fill: muted, weight: "semibold")[Technologies] \
      #v(0.15em)
      #text(9.8pt, fill: ink)[PostgreSQL 17, Python 3.13, Streamlit, Plotly, ECharts, Docker]
    ])
  #v(0.85cm)
  #line(length: 100%, stroke: 0.5pt + rule-light)
  #v(0.3cm)
  #text(9pt, fill: muted)[Année universitaire 2026-2027 #h(1fr) Rapport technique]
]
#set page(numbering: "1",
  header: context {
    set text(8.6pt, fill: muted)
    [#text(fill: marine, weight: "semibold")[Neo-Sousse 2030] #h(1fr) Rapport de projet]
    v(-5pt); line(length: 100%, stroke: 0.5pt + rule)
  },
  footer: context {
    set text(8.6pt, fill: muted)
    line(length: 100%, stroke: 0.5pt + rule-light)
    v(-4pt)
    [Année universitaire 2026-2027 #h(1fr) #counter(page).display("1")]
  })
#counter(page).update(1)

#{
  set par(leading: 0.54em)
  set outline.entry(fill: repeat(text(fill: rule)[.]))
  show outline.entry.where(level: 1): it => {
    v(0.5em, weak: true)
    strong(text(fill: marine, it))
  }
  show outline.entry.where(level: 2): it => block(above: 0.34em, text(size: 9.5pt, fill: ink, it))
  outline(title: [Table des matières], depth: 2, indent: 1.2em)
}

#heading(level: 1, numbering: none)[Abréviations]

Les abréviations utilisées dans ce rapport et dans ses graphiques sont expliquées ici.

#tab((0.8fr, 3.2fr), [Signification des abréviations],
  e(([Abréviation], [Signification])),
  [1FN, 2FN, 3FN], [Première, deuxième et troisième formes normales],
  [AIE], [Agence internationale de l'énergie],
  [API], [_Application Programming Interface_ : service auquel un programme peut demander des données],
  [BCNF], [_Boyce-Codd Normal Form_, forme normale de Boyce-Codd : règle qui évite les répétitions dans une base],
  [CAMS], [_Copernicus Atmosphere Monitoring Service_, service européen de surveillance de l'atmosphère],
  [CC BY 4.0], [Licence _Creative Commons Attribution_ 4.0 : usage libre si la source est citée],
  [CO₂, CO₂e], [Dioxyde de carbone ; équivalent en dioxyde de carbone],
  [CSV], [_Comma-Separated Values_ : fichier texte contenant un tableau],
  [ETL], [_Extract, Transform, Load_ : extraire, nettoyer et charger les données],
  [HTML], [_HyperText Markup Language_, langage des pages web],
  [IA ; IA2], [Intelligence artificielle ; nom de la section d'études],
  [JSON], [_JavaScript Object Notation_ : format de texte pour échanger des données],
  [kg, kWh, ms], [Kilogramme, kilowattheure, milliseconde],
  [ODbL], [_Open Database License_, licence des données d'OpenStreetMap],
  [OMS], [Organisation mondiale de la santé],
  [OSRM], [_Open Source Routing Machine_, calculateur d'itinéraires routiers],
  [PM2.5], [Particules fines dans l'air, de moins de 2,5 micromètres],
  [PNG, PDF], [_Portable Network Graphics_, format d'image ; _Portable Document Format_, format de document],
  [SQL], [_Structured Query Language_, langage pour interroger une base de données],
  [TND], [Dinar tunisien],
  [UUID], [_Universally Unique Identifier_, identifiant unique],
  [µg/m³], [Microgramme par mètre cube d'air])

= Introduction

== Contexte

La ville imaginaire de *Neo-Sousse 2030* veut mieux gérer ses ressources grâce aux données. Elle possède des capteurs, des équipes de maintenance, des véhicules autonomes et des citoyens volontaires. Chaque domaine produit des informations. Sans base commune, ces informations sont difficiles à comparer.

La ville est imaginaire, mais elle s'appuie sur la vraie ville de Sousse : ses six arrondissements, ses routes et la qualité de son air viennent de sources publiques.

Le projet consiste à construire une plateforme qui *collecte*, *nettoie*, *stocke*, *analyse* et *affiche* ces données. Il répond au cahier des charges du module, qui comporte une partie théorique (tâches 1 à 8) et une partie pratique (tâches 9 à 11).

== Questions à résoudre

La plateforme doit répondre à cinq questions métiers :

+ Quelles sont les zones les plus polluées sur les dernières 24 heures ?
+ Quel est le taux de disponibilité des capteurs par arrondissement ?
+ Quels sont les citoyens les plus engagés ?
+ Combien d'interventions prédictives ont eu lieu ce mois-ci, et quelle économie ont-elles générée ?
+ Quels trajets de véhicules autonomes ont le plus réduit le CO₂ ?

Deux analyses ont été ajoutées : le lien entre le trafic et la pollution, et la détection des mesures anormales.

== Résultats en bref

#tab((1fr, 2.1fr), [Résumé du projet],
  e(([Élément], [Résultat])),
  [Base de données], [15 tables, toutes en BCNF, et 7 vues SQL],
  [Données], [48 148 lignes chargées, dont 42 614 mesures sur 60 jours (8 640 valeurs réelles de PM2.5)],
  [Qualité], [43 lignes incorrectes détectées et rejetées par l'ETL],
  [Interface], [Un tableau de bord avec 4 indicateurs, 6 onglets et un menu de filtres],
  [Performance], [Les cinq questions métiers sont calculées en moins de 1 ms],
  [Qualité de l'air], [2 jours sur 59 au-dessus du seuil de l'OMS, et en moyenne un pic vers 20 h],
  [Tests], [16 tests automatiques, tous réussis])

#note[*Important.* Le projet n'a *aucun capteur physique*. Il mélange des données *réelles* et des données *simulées*. La pollution #ref-n(1), les arrondissements et les routes #ref-n(3, 4) et les facteurs de CO₂ #ref-n(5, 6, 7, 8) viennent de sources publiques. Les autres capteurs, la maintenance, les citoyens et les véhicules sont simulés, car aucune donnée publique n'a été trouvée pour Sousse. Le détail est donné plus loin (@donnees).]

= Vue d'ensemble de la plateforme

== Architecture

La plateforme suit un chemin simple, de gauche à droite. Chaque étape a un seul rôle et un seul fichier principal.

#fig("01_architecture", [Architecture générale : des sources de données jusqu'au tableau de bord])

+ *Préparation* : un programme télécharge les données réelles. Un autre les complète par une simulation et crée 15 fichiers CSV.
+ *ETL* : un autre programme lit ces fichiers, retire les erreurs et charge le reste dans la base.
+ *Base de données* : PostgreSQL garde les données et vérifie les règles. Les vues SQL calculent les réponses.
+ *Tableau de bord* : Streamlit, Plotly et ECharts affichent les résultats dans le navigateur.
+ *Rapport quotidien* : un programme écrit chaque jour un bilan de la qualité de l'air.

Le tableau de bord ne lit jamais les fichiers CSV. Il interroge seulement la base. Ainsi, tous les écrans utilisent les mêmes données nettoyées.

== Organisation des fichiers

#tab((1.1fr, 2fr), [Fichiers principaux du projet],
  e(([Fichier], [Rôle])),
  [`sql/01_tables.sql`], [Tables, contraintes, index et règle des deux techniciens],
  [`sql/02_views.sql`], [Vues `q1` à `q5` (questions métiers), `a1` et `a2` (analyses)],
  [`src/fetch_real_data.py`], [Téléchargement des données réelles dans `data/real`],
  [`src/generate_data.py`], [Assemblage des données réelles et simulées],
  [`src/etl.py`], [Extraction, nettoyage et chargement],
  [`src/db.py`], [Connexion à la base, partagée par tous les programmes],
  [`src/daily_report.py`], [Rapport quotidien de qualité de l'air],
  [`dashboard.py`], [Tableau de bord interactif],
  [`tests/`], [Tests automatiques],
  [`docker-compose.yml`], [Démarrage de PostgreSQL])

= Technologies utilisées

Ce chapitre présente chaque outil : ce qu'il fait, où il est utilisé et pourquoi il a été choisi.

#tab((1.05fr, 0.65fr, 2.4fr), [Technologies et versions],
  e(([Technologie], [Version], [Rôle dans le projet])),
  [PostgreSQL], [17], [Stocker les données, vérifier les règles, calculer les réponses],
  [SQL et PL/pgSQL], [--], [Écrire les tables, les vues et le trigger],
  [Docker Compose], [--], [Lancer PostgreSQL de la même façon sur chaque ordinateur],
  [Python], [3.13], [Générer, nettoyer, charger et afficher les données],
  [pandas], [3.1], [Manipuler les tableaux de données],
  [psycopg], [3.3], [Relier Python à PostgreSQL],
  [Open-Meteo, OSRM], [--], [Fournir les données réelles : air, jour et nuit, itinéraires],
  [Streamlit], [1.69], [Créer la page web du tableau de bord],
  [Plotly], [7.2], [Cartes géographiques du tableau de bord et figures du rapport],
  [ECharts (intégré)], [via Streamlit], [Matrice horaire, barres, tendances et objectifs],
  [python-dotenv], [1.2], [Lire le mot de passe dans un fichier `.env` privé],
  [uv], [--], [Installer les bibliothèques Python avec des versions fixes],
  [pytest], [9.2], [Exécuter les tests],
  [Ruff], [0.17], [Contrôler la qualité du code Python])

== Stockage : PostgreSQL

PostgreSQL est un système de gestion de base de données relationnelle. Il est libre, solide et recommandé par le cahier des charges. Le projet utilise plusieurs de ses possibilités :

- *les contraintes* (`PRIMARY KEY`, `FOREIGN KEY`, `CHECK`, `UNIQUE`), qui refusent les données incorrectes ;
- *les vues*, qui donnent un nom à une requête et évitent de la recopier ;
- *les fonctions de fenêtrage* (`OVER`), qui comparent une mesure aux autres mesures du même capteur ;
- *la fonction* `corr`, qui calcule une corrélation directement en SQL ;
- *la commande* `COPY`, beaucoup plus rapide qu'une suite d'`INSERT` ;
- *les transactions*, qui valident tout le chargement ou rien du tout.

== Exécution : Docker Compose

Docker lance PostgreSQL dans un *conteneur*, c'est-à-dire un environnement isolé. Il n'est donc pas nécessaire d'installer PostgreSQL à la main. Au premier démarrage, le conteneur exécute les fichiers du dossier `sql/` et crée les tables et les vues. La base est accessible seulement depuis l'ordinateur local (`127.0.0.1`).

== Traitement : Python, pandas et psycopg

*Python* est le langage commun de tous les programmes. *pandas* représente chaque fichier CSV sous la forme d'un tableau : une ligne de code suffit pour trouver les doublons ou les valeurs manquantes. *psycopg* envoie les requêtes SQL et transmet les paramètres séparément du texte de la requête, ce qui protège contre les injections SQL.

== Données réelles : Open-Meteo et OSRM

Une *API* est un service web auquel un programme peut demander des données. Le programme `fetch_real_data.py` en utilise deux, gratuites et sans inscription :

- *Open-Meteo* #ref-n(1, 2) donne, pour chaque arrondissement, le PM2.5 heure par heure et l'alternance du jour et de la nuit ;
- *OSRM* #ref-n(4) calcule un itinéraire sur les routes d'OpenStreetMap #ref-n(3) : distance, durée et tracé.

Les réponses arrivent au format JSON. Le programme garde les 60 derniers jours, refuse les fichiers incomplets et enregistre des fichiers CSV. Toutes les sources sont présentées plus loin (@donnees).

== Affichage : Streamlit, Plotly et ECharts

*Streamlit* transforme un programme Python en page web, sans écrire de HTML ni de JavaScript. Il fournit le menu de filtres (`st.popover` et `st.pills`), les onglets à chargement paresseux, les cartes (`st.card`), les indicateurs (`st.metric`) et les tableaux. Un cache de 60 secondes évite de répéter la même requête. La police web est `IBM Plex Sans` / `IBM Plex Mono` ; ce rapport PDF et ses figures utilisent `Segoe UI` / `Consolas` (polices système reconnues sans avertissement par Typst et Edge), avec la même palette marine `#164E63`.

*Plotly* dessine les cartes géographiques interactives (fond CARTO #ref-n(10) et OpenStreetMap #ref-n(3)) ainsi que les figures statiques de ce rapport. *ECharts* (intégré à Streamlit 1.69 via `st.echarts_chart`) trace les graphiques analytiques du tableau de bord.

#tab((1.25fr, 1.35fr, 1.8fr), [Fonctions graphiques utilisées dans le tableau de bord],
  e(([Fonction], [Type de graphique], [Utilisation])),
  [`px.density_map` + `go.Scattermap`], [Carte thermique et points], [PM2.5 (échelle fixe 0--35 µg/m³)],
  [`px.scatter_map`], [Carte de points], [Dernière position des véhicules],
  [`st.echarts_chart`], [Matrice, barres, courbes], [PM2.5 par heure, décalage, disponibilité, coûts, citoyens, CO₂])

== Qualité : uv, pytest et Ruff

*uv* installe exactement les mêmes versions des bibliothèques grâce au fichier `uv.lock`. *pytest* vérifie que les règles et les calculs sont corrects. *Ruff* signale les erreurs de style et les oublis dans le code.

== Choix écartés

*TimescaleDB*, une extension de PostgreSQL pour les séries temporelles, est proposée en option par le cahier des charges. Une première version du projet l'utilisait. Elle a été retirée, car un simple index suffit pour environ 43 000 mesures. *React* et *Power BI* étaient aussi possibles. Streamlit a été préféré, car il permet de tout écrire en Python.

= Conception de la base de données

== Diagramme entité-association <ea>

Le diagramme de la page suivante contient 13 entités, réparties en quatre domaines : capteurs, maintenance, citoyens et véhicules. L'arrondissement relie les capteurs et les trajets.

Principaux choix de modélisation :

- *Arrondissement* : le cahier des charges ne le décrit pas comme une entité, mais les questions 1 et 2 en ont besoin.
- *Mesure* : elle est nécessaire pour calculer la pollution. Un capteur mesure une seule grandeur, fixée par son type.
- *Validation par IA* : une intervention reçoit un seul verdict. Le verdict et la confiance sont donc de simples attributs.
- *Entités faibles* : une mesure, une position, un trajet ou une préférence de mobilité n'existe pas sans le capteur, le véhicule ou le citoyen dont elle dépend.

#page(flipped: true, margin: (x: 1.4cm, top: 1.9cm, bottom: 1.4cm))[
  #align(center + horizon, fig("02_diagramme_entite_association", [Diagramme entité-association avec les cardinalités (min,max)], largeur: 23.6cm, cadre: false))
]

== Cardinalités <card>

La cardinalité *(min,max)* indique combien de fois une entité participe à une association. Par exemple, un capteur a un seul propriétaire (1,1), mais un propriétaire peut avoir plusieurs capteurs (0,N).

#tab((1.6fr, 1.1fr, 2.3fr), [Cardinalités et justification],
  e(([Association], [Cardinalités], [Justification])),
  [Arrondissement -- Capteur], [(0,N) -- (1,1)], [Un capteur est installé à un seul endroit.],
  [Propriétaire -- Capteur], [(0,N) -- (1,1)], [La municipalité ou un partenaire privé.],
  [Type -- Capteur], [(0,N) -- (1,1)], [Un capteur a exactement un type.],
  [Capteur -- Mesure], [(0,N) -- (1,1)], [Un capteur neuf n'a pas encore de mesure.],
  [Capteur -- Intervention], [(0,N) -- (1,1)], [Une intervention concerne un seul capteur.],
  [Intervention -- Technicien], [*(2,N)* -- (0,N)], [Un technicien intervient, un autre valide.],
  [Citoyen -- Mobilité], [(0,N) -- (1,1)], [Les préférences sont multiples et facultatives.],
  [Citoyen -- Consultation], [(0,N) -- (0,N)], [Historique de participation.],
  [Véhicule -- Trajet], [(0,N) -- (1,1)], [Un trajet est fait par un seul véhicule.],
  [Véhicule -- Position], [(0,N) -- (1,1)], [Suivi du véhicule dans le temps.],
  [Arrondissement -- Trajet], [(0,N) -- (1,1)], [Deux associations : origine et destination.])

== Modèle relationnel <relationnel>

Chaque entité devient une table. Les deux associations « plusieurs à plusieurs » deviennent aussi des tables : `intervention_technician` et `participation`. On obtient 15 tables. La clé primaire est *en gras* et la clé étrangère est précédée de \#.

#block(inset: (left: 0.4em))[
  #set par(justify: false, spacing: 0.72em)
  #set text(size: 10pt)
  - district (*district_id*, name, latitude, longitude)
  - owner (*owner_id*, owner_type, name, address, phone, email)
  - sensor_type (*type_code*, measure, unit)
  - sensor (*sensor_id*, \#type_code, \#owner_id, \#district_id, latitude, longitude, status, installed_on)
  - sensor_reading (*\#sensor_id, ts*, value)
  - technician (*technician_id*, name, certification)
  - intervention (*intervention_id*, \#sensor_id, performed_at, nature, duration_min, cost_tnd, co2_reduction_kg, ai_verdict, ai_confidence)
  - intervention_technician (*\#intervention_id, \#technician_id*, role)
  - citizen (*citizen_id*, name, address, phone, email, engagement_score)
  - citizen_mobility (*\#citizen_id, mode*)
  - consultation (*consultation_id*, title, held_on)
  - participation (*\#citizen_id, \#consultation_id*)
  - vehicle (*license_plate*, vehicle_type, energy)
  - vehicle_position (*\#license_plate, ts*, latitude, longitude)
  - trip (*\#license_plate, started_at*, \#origin_id, \#destination_id, duration_min, co2_saved_kg)
]

Les clés étrangères `origin_id` et `destination_id` pointent toutes les deux vers `district`. Les colonnes `district.name` et `citizen.email` sont aussi uniques : ce sont des clés candidates.

== Clés primaires et clés étrangères <cles>

La clé primaire identifie chaque ligne. La clé étrangère relie deux tables et empêche de citer un élément qui n'existe pas.

#tab((1.25fr, 1.4fr, 2.1fr), [Clés de chaque table],
  e(([Table], [Clé primaire], [Clés étrangères])),
  [district], [district_id], [--],
  [owner], [owner_id], [--],
  [sensor_type], [type_code], [--],
  [sensor], [sensor_id (UUID)], [type_code, owner_id, district_id],
  [sensor_reading], [sensor_id, ts], [sensor_id],
  [technician], [technician_id], [--],
  [intervention], [intervention_id], [sensor_id],
  [intervention_technician], [intervention_id, technician_id], [intervention_id, technician_id],
  [citizen], [citizen_id], [--],
  [citizen_mobility], [citizen_id, mode], [citizen_id],
  [consultation], [consultation_id], [--],
  [participation], [citizen_id, consultation_id], [citizen_id, consultation_id],
  [vehicle], [license_plate], [--],
  [vehicle_position], [license_plate, ts], [license_plate],
  [trip], [license_plate, started_at], [license_plate, origin_id et destination_id (vers district)])

== Analyse des redondances <redondances>

Une redondance est une information écrite plusieurs fois. Elle prend de la place et peut créer des contradictions.

#tab((1.5fr, 1.5fr), [Redondances évitées],
  e(([Redondance possible], [Solution])),
  [Coordonnées du propriétaire répétées sur chaque capteur], [Table `owner`],
  [Unité répétée sur chaque mesure], [Table `sensor_type`],
  [Arrondissement répété sur chaque mesure], [Jointure avec `sensor`],
  [Heure de fin d'une intervention], [Non stockée : début + durée],
  [Taux de disponibilité, nombre de participations, économies], [Calculés dans les vues],
  [Plusieurs modes de mobilité dans une colonne], [Table `citizen_mobility`])

Deux colonnes sont gardées volontairement : `trip.co2_saved_kg` et `citizen.engagement_score`. Le cahier des charges les demande, et elles ne peuvent pas être recalculées avec les autres données stockées.

== Dépendances fonctionnelles <df>

Une dépendance fonctionnelle *A → B* signifie : si l'on connaît A, on connaît B. Par exemple, l'identifiant d'un capteur donne son type et son statut.

#fig("03_dependances_fonctionnelles", [Graphe des dépendances fonctionnelles de chaque relation])

== Formes normales <fn>

- *1FN* : chaque colonne contient une seule valeur. Les listes ont leur propre table.
- *2FN* : dans une table à clé composée, les autres colonnes dépendent de la clé entière. Une valeur mesurée dépend du capteur *et* de l'instant.
- *3FN* : une colonne non clé ne dépend pas d'une autre colonne non clé.
- *BCNF* : la partie gauche de chaque dépendance est une clé candidate.

#tab((2.2fr, 0.6fr, 2fr), [Forme normale de chaque table],
  e(([Tables], [Forme], [Justification])),
  [district, citizen], [BCNF], [Deux clés candidates, seules parties gauches],
  [owner, sensor_type, sensor, technician, intervention, consultation, vehicle], [BCNF], [Une clé simple, seule partie gauche],
  [sensor_reading, intervention_technician, vehicle_position, trip], [BCNF], [Clé composée, dépendance totale],
  [citizen_mobility, participation], [BCNF], [Toutes les colonnes font partie de la clé])

== Décomposition en BCNF <bcnf>

#block(sticky: true)[Le schéma final est déjà en BCNF. L'exemple suivant montre comment les tables de mesures ont été obtenues à partir d'une seule grande relation R.]

#fig("04_decomposition_bcnf", [Décomposition de la relation des mesures en trois tables])

Dans R, `sensor_id → type_code` et `type_code → measure, unit` posent problème, car leur partie gauche n'est pas une clé. On sépare donc R en deux étapes. La décomposition est *sans perte* : à chaque étape, la colonne commune est la clé de l'une des deux tables obtenues. Elle *préserve les dépendances* : chacune se vérifie dans une seule table.

= Réalisation de la base de données <realisation>

== Contraintes <contraintes>

Les règles du cahier des charges sont placées dans la base. Elles restent donc valables, quel que soit le programme qui écrit les données.

#tab((1.5fr, 1.7fr), [Règles métier et mise en œuvre],
  e(([Règle], [Mise en œuvre])),
  [Un technicien ne valide pas son propre travail], [Clé primaire (`intervention_id`, `technician_id`)],
  [Un intervenant et un validateur au minimum], [Trigger différé `check_two_technicians`],
  [Un technicien est certifié], [`certification NOT NULL`],
  [Type, statut, nature, énergie : valeurs fixées], [`CHECK (… IN (…))`],
  [Mesures et coûts positifs, score entre 0 et 100], [`CHECK`],
  [Origine différente de la destination], [`CHECK (origin_id <> destination_id)`])

== Règle des deux techniciens

Cette règle concerne plusieurs lignes à la fois. Un simple `CHECK` ne suffit pas. Le projet utilise un *trigger différé* : la vérification attend la fin de la transaction (`COMMIT`). C'est nécessaire, car l'intervention est insérée avant ses techniciens.

```sql
CREATE CONSTRAINT TRIGGER two_technicians_on_intervention
    AFTER INSERT ON intervention
    DEFERRABLE INITIALLY DEFERRED
    FOR EACH ROW EXECUTE FUNCTION check_two_technicians();
```

== Données réelles et simulées <donnees>

=== Données réelles

Le projet n'a pas de capteurs dans la ville. Les capteurs de la base sont *virtuels* : ceux de qualité de l'air reçoivent des données publiques, les autres reçoivent des valeurs simulées. Les numéros renvoient à la liste des références, à la fin du rapport.

#tab((1.25fr, 1.6fr, 1.7fr), [Données réelles et leurs sources],
  e(([Donnée], [Source], [Utilisation])),
  [PM2.5, heure par heure, 60 jours], [Modèle CAMS (Copernicus), par Open-Meteo #ref-n(1)], [Mesures des capteurs d'air virtuels, jamais modifiées],
  [Jour ou nuit], [Open-Meteo #ref-n(2)], [Heures d'allumage de l'éclairage public],
  [Centre des 6 arrondissements], [OpenStreetMap #ref-n(3)], [Table `district`],
  [30 itinéraires : distance, durée, tracé], [OpenStreetMap #ref-n(3), calcul par OSRM #ref-n(4)], [Trajets et positions des véhicules],
  [Électricité en Tunisie : 560 g CO₂e/kWh en 2025], [Ember, par Our World in Data #ref-n(5)], [Émissions d'un véhicule électrique],
  [Voitures à essence, hybride et électrique], [Gouvernement britannique, 2026 #ref-n(6)], [Émissions et consommation par km],
  [Hydrogène : 11 kg CO₂e par kg, 0,84 kg pour 100 km], [AIE #ref-n(7) et Toyota #ref-n(8)], [Émissions d'un véhicule à hydrogène],
  [Seuil de PM2.5 : 15 µg/m³ sur 24 h], [OMS #ref-n(9)], [Repère dans les graphiques et le rapport quotidien])

#note[*Une limite à connaître.* Les valeurs de PM2.5 sont calculées par un modèle scientifique : ce ne sont pas des mesures de capteurs dans la rue. Le modèle est peu précis à l'échelle d'une ville, avec un point tous les 11 km environ. Sousse Medina et Sousse Jawhara ont donc les mêmes valeurs. C'est aussi le cas de Sousse Riadh et Hammam Sousse.]

Les fichiers téléchargés sont gardés dans `data/real`. Le projet fonctionne donc sans connexion, et les résultats restent les mêmes.

=== Données simulées

Le programme `generate_data.py` crée le reste. Une graine aléatoire fixe (2026) produit toujours les mêmes tirages. Voici les principales règles :

- le trafic a deux pics, vers 8 h et 18 h ;
- chaque arrondissement a son propre niveau de trafic ;
- les bacs à déchets se remplissent pendant la journée et sont vidés à 5 h ;
- environ une mesure simulée sur 2 000 est multipliée par 4 pour imiter une panne ;
- quelques lignes fausses sont ajoutées pour tester le nettoyage.

#tab((1.6fr, 0.7fr, 1.6fr, 0.7fr), [Nombre de lignes chargées par table], aligner: (left, right, left, right),
  e(([Table], [Lignes], [Table], [Lignes])),
  [sensor_reading], [42 614], [sensor], [30],
  [vehicle_position], [3 600], [vehicle], [12],
  [trip], [720], [technician], [10],
  [intervention_technician], [360], [consultation], [8],
  [participation], [292], [district], [6],
  [citizen_mobility], [208], [sensor_type], [5],
  [intervention], [180], [owner], [3],
  [citizen], [100], [*Total*], [*48 148*])

== Vues SQL

Chaque question correspond à une vue. Le tableau de bord n'a plus qu'à lire le résultat.

#tab((1.55fr, 2.4fr), [Les sept vues du projet],
  e(([Vue], [Réponse donnée])),
  [`q1_polluted_zones`], [PM2.5 moyen et maximal par arrondissement sur 24 heures],
  [`q2_sensor_availability`], [Part des capteurs actifs par arrondissement],
  [`q3_engaged_citizens`], [Citoyens classés par score d'engagement],
  [`q4_predictive_savings`], [Interventions prédictives du mois et économies],
  [`q5_top_trips`], [Trajets classés par CO₂ économisé],
  [`a1_traffic_pollution_lag`], [Corrélation trafic-pollution pour un décalage de 0 à 4 h],
  [`a2_sensor_anomalies`], [Mesures très éloignées des valeurs habituelles])

#block(sticky: true)[Exemple avec la première question :]

```sql
CREATE VIEW q1_polluted_zones AS
SELECT d.name AS district,
       round(avg(r.value)::numeric, 1) AS avg_pm25,
       round(max(r.value)::numeric, 1) AS max_pm25
FROM sensor_reading r
JOIN sensor s   USING (sensor_id)
JOIN district d USING (district_id)
WHERE s.type_code = 'air_quality'
  AND r.ts > (SELECT max(ts) FROM sensor_reading) - INTERVAL '24 hours'
GROUP BY d.name
ORDER BY avg_pm25 DESC;
```

Les « dernières 24 heures » sont comptées à partir de la dernière mesure chargée, et non de l'heure actuelle. Ainsi, le résultat ne devient pas vide quand les données vieillissent.

= Traitement des données <traitement>

== Les trois étapes de l'ETL

ETL signifie _Extract, Transform, Load_ : extraire, transformer, charger.

#fig("05_etapes_etl", [Étapes du programme `src/etl.py`], largeur: 74%)

- *Extraire* : pandas lit les 15 fichiers CSV.
- *Transformer* : le programme retire les lignes fausses et garde le motif de chaque rejet. Il met aussi les adresses e-mail en minuscules.
- *Charger* : les tables sont vidées puis remplies avec `COPY`, dans l'ordre des clés étrangères.

Le chargement se fait dans *une seule transaction*. En cas d'erreur, PostgreSQL garde les anciennes données. On peut aussi relancer le programme : le résultat reste le même.

#tab((1.5fr, 1.9fr, 0.6fr), [Lignes rejetées], aligner: (left, left, right),
  e(([Table], [Motif], [Lignes])),
  [sensor_reading], [Doublon], [20],
  [sensor_reading], [Valeur manquante], [10],
  [sensor_reading], [Valeur négative], [10],
  [sensor_reading], [Capteur inconnu], [1],
  [intervention et intervention_technician], [Intervenant ou validateur absent], [1 + 1],
  [*Total*], [], [*43*])

== Rapport quotidien automatique

Le programme `daily_report.py` écrit un rapport en français et un autre en anglais. Il calcule, pour le dernier jour complet, la moyenne et le pic de PM2.5 de chaque arrondissement. Il compare la moyenne au seuil de l'OMS (15 µg/m³ sur 24 heures) #ref-n(9) et compte les mesures anormales. Le résultat est un fichier Markdown. Avec l'option `--schedule`, le rapport est produit chaque jour à 7 h, tant que le programme reste ouvert.

#tab((1.6fr, 1fr, 0.8fr, 1.2fr), [Extrait du rapport du 28 décembre 2026 (µg/m³)], aligner: (left, right, right, left),
  e(([Arrondissement], [Moyenne], [Pic], [Seuil OMS (15)])),
  [Sidi Abdelhamid], [5,9], [9,2], [respecté],
  [Hammam Sousse], [5,6], [8,8], [respecté],
  [Sousse Jawhara], [5,6], [8,3], [respecté],
  [Sousse Riadh], [5,6], [8,8], [respecté],
  [Sousse Medina], [5,6], [8,3], [respecté],
  [Akouda], [4,8], [7,7], [respecté])

= Tableau de bord <tableau>

== Organisation de la page

Le tableau de bord tient sur une seule page. Il existe *en français et en anglais* : on change de langue avec un bouton, et l'onglet ouvert reste le même. L'adresse `/?lang=fr` ouvre directement la version française.

- *En haut à droite*, trois commandes : la langue, la liste des *Abréviations* avec leur signification, et les *Filtres* pour choisir les arrondissements. Sans choix, toute la ville est affichée.
- *Sous le titre*, une ligne rappelle qu'il n'y a pas de capteurs physiques, cite les sources réelles avec leurs liens et indique ce qui est simulé.
- *Sous cette ligne*, quatre indicateurs clés : particules fines, capteurs disponibles, économies prédictives et dioxyde de carbone évité.
- *Au centre*, six onglets. Chaque panneau a un bouton *Requête* qui montre la requête SQL exécutée. Dans l'onglet *Qualité de l'air*, on choisit une période de 7, 14, 30 ou 60 jours pour la carte et le graphique par heure.
- *En bas de page*, le panneau *Qualité des données et rapport quotidien* montre la taille des 15 tables, les lignes rejetées et le dernier rapport quotidien, à télécharger.

#capture("air", [Onglet « Qualité de l'air » : indicateurs, carte et graphique par heure])

#tab((1.3fr, 0.9fr, 2.2fr), [Les quatre indicateurs clés],
  e(([Indicateur], [Valeur], [Signification])),
  [Particules fines (PM2.5), 24 heures], [6,8 µg/m³], [Moyenne des arrondissements choisis, comparée à la limite de 15 de l'Organisation mondiale de la santé],
  [Capteurs disponibles], [73 %], [22 capteurs actifs sur 30, pour un objectif de 90 % fixé par le projet],
  [Économies prédictives, décembre 2026], [18 723 dinars], [23 interventions prédictives approuvées sur 25, toute la ville],
  [Dioxyde de carbone (CO₂) évité], [579 kg], [Total des 720 trajets liés aux arrondissements choisis])

== Contenu des onglets

#tab((0.85fr, 1.95fr, 1.65fr), [Contenu de chaque onglet],
  e(([Onglet], [Graphiques], [Tableaux])),
  [Qualité de l'air], [Carte des particules fines, moyenne par heure, lien entre trafic et pollution], [Zones les plus polluées sur 24 heures (`q1`)],
  [Capteurs], [Capteurs disponibles par arrondissement (`q2`), état par type de capteur], [50 dernières mesures anormales (`a2`)],
  [Maintenance], [Coût moyen par nature, interventions par mois], [Bilan par nature, détail des économies (`q4`)],
  [Citoyens], [Les 15 citoyens les plus engagés, transports utilisés], [Les 20 citoyens les plus engagés (`q3`)],
  [Véhicules], [Dernière position des véhicules, dioxyde de carbone évité par énergie], [Les 20 trajets les plus économes (`q5`)],
  [Rejeu en direct], [Courbe des dernières 24 heures d'un capteur], [Valeur et variation des 30 capteurs, alertes])

#capture("vehicles", [Onglet « Véhicules » : dernière position et dioxyde de carbone évité par énergie], largeur: 90%)

#capture("sensors", [Onglet « Capteurs » : disponibilité, état par type et mesures anormales], largeur: 90%)

#capture("maintenance", [Onglet « Maintenance » : coût moyen, interventions par mois et bilan], largeur: 90%)

== Rejeu en direct

Chaque capteur donne *une mesure par heure*. Pour voir les valeurs évoluer, l'onglet *Rejeu en direct* relit les mesures enregistrées et avance de 3 heures toutes les 3 secondes. On peut choisir le pas (1, 3 ou 6 heures) et la durée entre deux étapes (3, 5 ou 10 secondes), faire une pause, recommencer et changer le jour de départ. Un rejeu couvre 7 jours de données au maximum.

Par défaut, il commence le 9 décembre à 12 h, jour du plus fort pic de pollution. Les mesures anormales apparaissent en rouge. *Rien n'est écrit dans la base* : les résultats de ce rapport ne changent pas. Il ne s'agit pas de capteurs physiques, et la page le précise.

#capture("live", [Onglet « Rejeu en direct » : les 30 capteurs pendant le pic du 9 décembre], largeur: 90%)

= Graphiques et résultats

Ce chapitre explique chaque graphique : *pourquoi* cette forme a été choisie et *ce qu'on peut lire*. Les figures sont faites avec Plotly, à partir des données de la base. La source des données est écrite en bas de chaque graphique. Certaines figures reprennent les graphiques du tableau de bord avec des textes en français ; les autres représentent des résultats que le tableau de bord montre sous forme de tableaux.

== Qualité de l'air

=== Carte thermique

#fig("06_carte_thermique_pollution", [Carte thermique du PM2.5], largeur: 76%)

*Pourquoi cette forme ?* Une carte montre tout de suite *où* se trouve le problème. La couleur va du jaune (faible) au rouge foncé (forte).

*Lecture.* Les six zones sont claires et presque de la même couleur : l'air est assez propre et l'écart entre les arrondissements est faible. Trois zones sont à 7,1 µg/m³. Akouda, au nord, est la moins touchée (5,5 µg/m³).

*Attention.* La couleur mélange les points proches. Pour comparer des valeurs exactes, il faut lire les nombres écrits sur la carte.

=== Pollution selon l'heure

#fig("07_pm25_par_heure", [Matrice de chaleur : PM2.5 par arrondissement et par heure], largeur: 84%)

*Pourquoi cette forme ?* Une matrice de chaleur croise deux informations : le lieu (lignes) et l'heure (colonnes). Six courbes sur un même graphique seraient plus difficiles à lire.

*Lecture.* Une bande foncée apparaît le soir, entre 19 h et 21 h. Elle existe dans tous les arrondissements. La moyenne atteint 11,8 µg/m³ à 20 h à Sousse Riadh et à Hammam Sousse. L'air est le plus propre au milieu de la journée. Les lignes identiques viennent du modèle, qui donne les mêmes valeurs aux arrondissements proches.

=== Zones les plus polluées (question 1)

#fig("08_zones_les_plus_polluees", [PM2.5 moyen des dernières 24 heures, vue `q1_polluted_zones`], largeur: 84%)

*Pourquoi cette forme ?* Des barres horizontales triées donnent un classement clair, et les noms longs restent lisibles. La ligne pointillée ajoute un repère : le seuil de l'OMS #ref-n(9).

*Lecture.* Sidi Abdelhamid est en tête avec 7,3 µg/m³, mais l'écart avec les suivants est très petit. Les six arrondissements sont loin du seuil : la moyenne la plus haute en représente environ la moitié.

=== Évolution sur deux mois

#fig("19_pm25_par_jour", [PM2.5 moyen de chaque jour dans l'arrondissement le plus pollué], largeur: 84%)

*Pourquoi cette forme ?* Une barre par jour montre les périodes calmes et les épisodes de pollution. Le rouge attire l'œil sur les jours au-dessus du seuil.

*Lecture.* Sur 59 jours complets, seuls deux dépassent le seuil de l'OMS : le 6 décembre, de très peu (15,1 µg/m³), et le 9 décembre (19,6 µg/m³).

== Lien entre trafic et pollution

=== Journée moyenne

#fig("10_trafic_et_pollution", [Trafic et PM2.5 au cours d'une journée moyenne], largeur: 84%)

*Pourquoi cette forme ?* Une courbe montre une évolution dans le temps. Le trafic et le PM2.5 n'ont pas la même unité. Chaque série est donc ramenée à un indice, où 100 est son maximum.

*Lecture.* Les deux courbes sont différentes. Le trafic a deux pics, à 8 h et 18 h. Le PM2.5 a un seul vrai pic, à 20 h, et reste assez haut pendant la nuit.

=== Corrélation selon le décalage

#fig("11_correlation_trafic_pollution", [Corrélation trafic-pollution, vue `a1_traffic_pollution_lag`], largeur: 84%)

*Pourquoi cette forme ?* Cinq barres suffisent pour comparer cinq décalages. La plus haute est plus foncée pour attirer l'œil.

*Lecture.* La corrélation ne dépasse pas 0,09. Il n'y a donc presque aucun lien linéaire entre les deux séries.

#note[Ce résultat est normal : la pollution est réelle, mais le trafic est *simulé*. On ne peut donc *rien conclure* sur l'effet du trafic à Sousse. La requête est prête : avec de vrais comptages routiers, elle donnerait une réponse utile.]

== Capteurs

=== Disponibilité (question 2)

#fig("09_disponibilite_capteurs", [Part des capteurs actifs, vue `q2_sensor_availability`], largeur: 84%)

*Pourquoi cette forme ?* L'échelle va de 0 à 100 %. On voit donc à la fois le classement et ce qui manque pour atteindre 100 %.

*Lecture.* Akouda et Sousse Riadh ont tous leurs capteurs actifs. Hammam Sousse est à 40 %. Chaque arrondissement n'a que 5 capteurs : une seule panne fait donc baisser le taux de 20 points. L'état des capteurs est simulé.

=== Mesures anormales

#fig("12_exemple_anomalie", [Épisode de pollution trouvé par la vue `a2_sensor_anomalies`], largeur: 84%)

*Pourquoi cette forme ?* La courbe grise donne la valeur habituelle à chaque heure. La courbe bleue donne la valeur du jour. L'écart se voit immédiatement.

*Méthode.* La vue calcule un *score z* : le nombre d'écarts-types entre une mesure et la moyenne du même capteur à la même heure. Au-delà de 3, la mesure est anormale. Comparer à la même heure évite de confondre le pic habituel du soir avec une anomalie.

*Lecture.* Le 9 décembre à 20 h, le PM2.5 atteint 48,2 µg/m³ à Sousse Medina, alors que la valeur habituelle est d'environ 10. Le score est de 5,4. Cet épisode est présent dans les données réelles : il n'a pas été ajouté.

La vue trouve 123 valeurs anormales sur 42 614. Parmi elles, 103 concernent l'air et correspondent à de vraies périodes de pollution. Les 20 autres concernent les capteurs simulés. Une valeur anormale n'est donc pas toujours une panne.

== Maintenance (question 4)

#fig("13_cout_interventions", [Coût moyen d'une intervention selon sa nature], largeur: 84%)

*Pourquoi cette forme ?* Il y a seulement trois catégories. Des barres verticales sont simples et directes.

*Lecture.* Une intervention curative coûte en moyenne 1 079 TND, contre 274 TND pour une intervention prédictive, soit presque quatre fois plus. Prévoir une panne coûte donc moins cher que la réparer. Ces coûts sont des hypothèses du générateur.

*Réponse à la question 4.* En décembre 2026, il y a eu *25 interventions prédictives*, dont 23 approuvées par l'IA. Elles ont généré *18 723 TND* d'économies. Le calcul est :

#align(center)[économie = coût curatif moyen pour le même type de capteur − coût réel]

Seules les interventions approuvées sont comptées.

== Citoyens (question 3)

#fig("14_citoyens_engages", [Les dix citoyens les plus engagés, vue `q3_engaged_citizens`], largeur: 70%)

*Pourquoi cette forme ?* Un classement de personnes se lit bien avec des barres horizontales. Le numéro distingue les citoyens qui portent le même nom.

*Lecture.* La première personne a un score de 98,8 sur 100. Ensuite, les scores se rapprochent : du quatrième au dixième, l'écart est inférieur à 5 points. Tous ces noms sont fictifs.

== Véhicules autonomes

=== Positions

#fig("15_positions_vehicules", [Dernière position connue des 12 véhicules], largeur: 62%)

*Pourquoi cette forme ?* La position est une information géographique : une carte de points est le choix naturel. Trois couleurs séparent les trois types de véhicules.

*Lecture.* Chaque véhicule est garé dans l'arrondissement où son dernier trajet s'est terminé. La flotte compte 6 navettes, 4 camions-bennes et 2 balayeuses. Entre le départ et l'arrivée, les positions suivent de vraies routes.

=== Meilleurs trajets (question 5)

#fig("16_trajets_co2", [Les dix liaisons où un trajet économise le plus de CO₂, vue `q5_top_trips`], largeur: 62%)

*Pourquoi cette forme ?* Plusieurs trajets suivent la même route et économisent la même quantité. Le graphique garde donc le meilleur trajet de chaque liaison.

*Lecture.* Le meilleur trajet va d'Akouda à Sidi Abdelhamid et économise 2,12 kg. Plus la route est longue, plus l'économie est grande. L'aller et le retour sont un peu différents, car les vraies routes ne sont pas toujours les mêmes dans les deux sens.

=== Effet de l'énergie

#fig("17_co2_par_energie", [CO₂ économisé par trajet selon l'énergie], largeur: 66%)

*Pourquoi cette forme ?* On compare une *moyenne par trajet*, et non un total. En effet, il y a plus de trajets électriques (300) que de trajets hybrides (180) : le total serait trompeur.

*Lecture.* L'hydrogène économise 1,06 kg par trajet, l'électrique 0,84 kg et l'hybride 0,41 kg. Cet ordre vient des émissions publiées #ref-n(5, 6, 7, 8) : environ 92, 114 et 163 g de CO₂e par km, contre 208 g pour une voiture à essence. Ces valeurs comptent aussi la production de l'énergie. Le véhicule électrique n'est donc pas à zéro, car l'électricité tunisienne vient surtout du gaz.

*Attention.* Ces facteurs concernent des voitures moyennes. Une navette ou un camion consomme plus. L'hydrogène est supposé produit à partir de gaz naturel.

= Performance et tests

== Vitesse des requêtes

La table des mesures est la plus grande. Un index sur la date permet de trouver rapidement les dernières 24 heures, sans lire toute la table.

#fig("18_performance_index", [Temps de la requête Q1 avec et sans index], largeur: 62%)

Avec l'index, la requête passe de 4,16 ms à 0,16 ms. Elle est environ *26 fois plus rapide*.

#tab((1.8fr, 1fr), [Temps d'exécution de chaque vue (meilleur de 9 essais)], aligner: (left, right),
  e(([Vue], [Temps])),
  [`q1_polluted_zones`], [0,16 ms],
  [`q2_sensor_availability`], [0,04 ms],
  [`q3_engaged_citizens`], [0,13 ms],
  [`q4_predictive_savings`], [0,11 ms],
  [`q5_top_trips`], [0,71 ms],
  [`a1_traffic_pollution_lag`], [39,50 ms],
  [`a2_sensor_anomalies`], [29,64 ms])

Les vues `a1` et `a2` sont plus lentes, car elles étudient tout l'historique. Elles restent sous 40 ms, ce qui est invisible pour l'utilisateur. Ces temps dépendent de l'ordinateur utilisé.

== Tests automatiques

Les 16 tests ont été exécutés avec pytest et *tous ont réussi*. Ils ne modifient pas les données : ceux qui écrivent dans la base utilisent une transaction annulée à la fin.

#tab((1fr, 0.5fr, 2.6fr), [Couverture des tests], aligner: (left, right, left),
  e(([Domaine], [Tests], [Ce qui est vérifié])),
  [ETL], [2], [Chaque type d'erreur est rejeté ; deux chargements donnent le même résultat],
  [Données réelles], [1], [Les 8 640 valeurs de PM2.5 arrivent dans la base sans changement],
  [Règles métier], [5], [Un intervenant et un validateur, différents et toujours présents],
  [Questions 1 à 5], [5], [Les résultats SQL sont comparés aux données d'origine avec pandas ou Python],
  [Analyses], [1], [Les cinq corrélations sont calculées et des anomalies sont trouvées],
  [Tableau de bord], [2], [Les six onglets s'ouvrent sans erreur, en français et en anglais ; le rejeu avance de 3 heures par étape])

= Limites et améliorations

#tab((1.5fr, 1.7fr), [Limites actuelles et pistes],
  e(([Limite], [Amélioration possible])),
  [Le PM2.5 vient d'un modèle peu précis à l'échelle d'une ville], [Installer de vrais capteurs dans chaque arrondissement],
  [Le trafic, l'énergie, les déchets et la maintenance sont simulés], [Demander des données à la municipalité],
  [L'économie d'une intervention est définie par une hypothèse], [Valider la formule avec l'encadrant],
  [Les coûts d'intervention sont supposés ; les facteurs de CO₂ concernent des voitures], [Utiliser les vrais coûts et la consommation réelle de la flotte],
  [Chaque arrondissement est représenté par un seul point, et non par ses vraies limites], [Utiliser les contours d'OpenStreetMap],
  [Les trajets des véhicules et les verdicts de l'IA sont simulés, même si les itinéraires sont réels], [Recevoir les positions en continu et brancher un vrai modèle],
  [Le rapport quotidien s'arrête si le programme est fermé], [Utiliser un planificateur du système],
  [Le tableau de bord affiche des noms de citoyens], [Ajouter des comptes et des droits d'accès avant tout usage réel],
  [Le fond des cartes demande une connexion internet], [Prévoir une connexion pendant la présentation])

= Conclusion <suite>

Le projet répond aux onze tâches du cahier des charges. La base de données contient 15 tables en BCNF, et les règles importantes sont vérifiées par PostgreSQL lui-même. L'ETL nettoie les données et explique chaque rejet. Le tableau de bord présente les résultats avec des graphiques adaptés à chaque question.

Les technologies choisies forment un ensemble simple : *PostgreSQL* pour stocker et calculer, *Python* pour traiter, *Streamlit*, *Plotly* et *ECharts* pour montrer, *Docker* pour démarrer facilement. Le projet reste ainsi court, testé et facile à expliquer.

Les données réelles apportent de vrais résultats : l'air est plutôt propre pendant ces deux mois, avec un pic le soir et un épisode de pollution le 9 décembre. Leur ajout a demandé peu de changements : les tables sont restées les mêmes. La suite la plus utile serait d'obtenir de vrais comptages routiers, pour étudier sérieusement le lien entre trafic et pollution.

#set heading(numbering: none)
= Références <references>

Le projet n'a aucun capteur physique. Voici la source de chaque donnée réelle. Toutes les pages ont été consultées le 29 décembre 2026.

#let source(n, corps) = [#block(breakable: false, above: 1em, grid(columns: (1.9em, 1fr), [\[#n\]], {
  set par(justify: false); corps })) #label("ref" + str(n))]

#heading(level: 2, outlined: false)[Données téléchargées]

#source(1)[*Copernicus Atmosphere Monitoring Service (CAMS)*, prévision européenne de la qualité de l'air, résolution d'environ 11 km. Données obtenues par Open-Meteo, _Air Quality API_, variable `pm2_5`, du 30 octobre au 29 décembre 2026. Licence CC BY 4.0. Valeurs non modifiées. \ #link("https://open-meteo.com/en/docs/air-quality-api")]
#source(2)[*Open-Meteo*, _Weather Forecast API_, variable `is_day`, même période. Licence CC BY 4.0. \ #link("https://open-meteo.com/en/docs")]
#source(3)[*Contributeurs d'OpenStreetMap*, routes et centres des délégations (relations 7150105 à 7150109 et 7150747). Licence ODbL. \ #link("https://www.openstreetmap.org/copyright")]
#source(4)[*Project OSRM*, _Open Source Routing Machine_, serveur de démonstration. Calcul de 30 itinéraires sur les routes d'OpenStreetMap. \ #link("https://project-osrm.org")]

#heading(level: 2, outlined: false)[Facteurs de CO₂]

#source(5)[*Ember (2026)*, traitement par Our World in Data, « Lifecycle carbon intensity of electricity generation ». Tunisie, 2025 : 560,29 g CO₂e/kWh. \ #link("https://ourworldindata.org/grapher/carbon-intensity-electricity")]
#source(6)[*Department for Energy Security and Net Zero (Royaume-Uni, 2026)*, _Greenhouse gas reporting: conversion factors 2026_. Voiture à essence : 161,52 + 45,99 g CO₂e/km. Voiture hybride : 129,61 + 33,15 g CO₂e/km. Voiture électrique : 0,20358 kWh/km. \ #link("https://www.gov.uk/government/publications/greenhouse-gas-reporting-conversion-factors-2026")]
#source(7)[*Agence internationale de l'énergie (2024)*, _Global Hydrogen Review 2024_. Hydrogène produit à partir de gaz naturel : 10 à 12 kg CO₂e par kg ; valeur utilisée : 11. Licence CC BY 4.0. \ #link("https://www.iea.org/reports/global-hydrogen-review-2024/ghg-emissions-of-hydrogen-and-its-derivatives")]
#source(8)[*Toyota (2023)*, _Mirai Technical Specification_. Consommation : 0,79 à 0,89 kg pour 100 km ; valeur utilisée : 0,84. \ #link("https://media.toyota.co.uk/wp-content/uploads/sites/5/pdf/230123M-Mirai-Tech-Spec.pdf")]

#heading(level: 2, outlined: false)[Seuil et fonds de carte]

#source(9)[*Organisation mondiale de la santé (2021)*, _WHO global air quality guidelines_. PM2.5 : 15 µg/m³ en moyenne sur 24 heures. \ #link("https://www.who.int/publications/i/item/9789240034228")]
#source(10)[*CARTO*, fond de carte « Positron », à partir des données d'OpenStreetMap. \ #link("https://carto.com/attributions")]

= Annexe A : lancer le projet

Il faut installer Docker et uv, puis exécuter ces commandes dans le dossier du projet :

```powershell
Copy-Item .env.example .env              # première fois : choisir un mot de passe
docker compose up -d --wait              # démarre PostgreSQL, crée tables et vues
uv sync                                  # installe les bibliothèques
uv run python -m src.generate_data       # assemble les données réelles et simulées
uv run python -m src.etl                 # nettoie et charge les données
uv run streamlit run dashboard.py        # ouvre le tableau de bord
```

Autres commandes utiles :

```powershell
uv run python -m src.fetch_real_data     # télécharge des données récentes
uv run python -m src.daily_report        # rapport de qualité de l'air
uv run pytest                            # tests
```

= Annexe B : conformité au cahier des charges

#tab((0.35fr, 2fr, 2.3fr), [Réponse à chaque tâche demandée],
  e(([N°], [Tâche], [Où la trouver])),
  [1], [Diagramme entité-association], [@ea],
  [2], [Cardinalités et contraintes justifiées], [@card et @contraintes],
  [3], [Modèle relationnel], [@relationnel],
  [4], [Analyse des redondances], [@redondances],
  [5], [Graphe minimal des dépendances fonctionnelles], [@df],
  [6], [Clés primaires et étrangères], [@cles],
  [7], [Formes normales (au moins 3FN)], [@fn : toutes les tables sont en BCNF],
  [8], [Décomposition BCNF], [@bcnf],
  [9], [Scripts SQL, données réalistes, vues], [@realisation ; dossier `sql/` et `src/generate_data.py`],
  [10], [Tableau de bord, indicateurs clés, cartes thermiques], [@tableau ; `dashboard.py`],
  [11], [ETL et analyse périodique], [@traitement ; `src/etl.py` et `src/daily_report.py`])

#tab((1.5fr, 2.6fr), [Réponse aux besoins fonctionnels],
  e(([Besoin], [Mise en œuvre])),
  [Capteurs : UUID, type, position, statut, date d'installation], [Tables `sensor` et `sensor_type`],
  [Propriétaire public ou privé et ses coordonnées], [Table `owner`],
  [Interventions : date, nature, durée, coût, CO₂, verdict de l'IA], [Table `intervention`],
  [Deux techniciens certifiés : un intervient, un valide], [Tables `technician` et `intervention_technician`, trigger],
  [Citoyens : profil, score, mobilité, consultations], [Tables `citizen`, `citizen_mobility`, `consultation`, `participation`],
  [Véhicules : plaque, type, énergie, trajets, suivi], [Tables `vehicle`, `trip`, `vehicle_position`],
  [Cinq questions métiers], [Vues `q1` à `q5`],
  [Innovation des requêtes], [Vues `a1` (décalage trafic-pollution) et `a2` (anomalies)])

= Annexe C : liste des figures

Chaque schéma et chaque graphique existe aussi en fichier PNG séparé, en haute définition, dans le dossier `rapport/graphiques`. Les captures d'écran sont dans `rapport/captures` (en français) et `rapport/captures/en` (en anglais).

#outline(title: none, target: figure.where(kind: image))
