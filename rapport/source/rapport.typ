// À compléter avant de rendre le rapport, puis relancer build.py
#let auteurs = "[Nom(s) de l'étudiant ou du binôme]"
#let encadrant = "[Nom de l'enseignant]"

#let bleu = rgb("#1b4f8f")
#let gris = rgb("#555555")
#set document(title: "Neo-Sousse 2030 : rapport de projet")
#set text(font: "Calibri", size: 11pt, lang: "fr", region: "FR")
#set par(justify: true, leading: 0.68em, spacing: 1em)
#set page(paper: "a4", margin: (x: 2.3cm, top: 2.4cm, bottom: 2.2cm))
#show raw: set text(font: "Consolas", size: 1em)
#show raw.where(block: false): set text(size: 1.14em)
#show raw.where(block: true): it => block(width: 100%, fill: rgb("#f6f7f9"), inset: 9pt,
  radius: 3pt, stroke: 0.5pt + rgb("#d9dde3"), breakable: false, text(size: 9.6pt, it))
#show link: set text(fill: bleu)
#set heading(numbering: "1.1")
#show heading: set text(fill: bleu)
#show heading.where(level: 1): it => {
  if not it.has("label") { pagebreak(weak: true) }  // un titre avec étiquette reste sur la page
  block(above: if it.has("label") { 2.4em } else { 0pt }, below: 1.1em, text(size: 19pt, it)) }
#show heading.where(level: 2): it => block(above: 1.6em, below: 0.8em, text(size: 14pt, it))
#show heading.where(level: 3): it => block(above: 1.3em, below: 0.6em, text(size: 11.5pt, it))
#show figure.caption: it => block(width: 92%, text(size: 9.5pt, fill: gris, it))
#show figure.where(kind: table): set figure.caption(position: top)
#show figure: set block(above: 1.3em, below: 1.4em)
#set figure(gap: 0.8em)
#set list(indent: 0.6em, spacing: 0.65em)

#let fig(nom, legende, largeur: 100%, cadre: true) = figure(
  box(stroke: if cadre { 0.5pt + rgb("#d9dde3") }, image("../graphiques/" + nom + ".png", width: largeur)),
  caption: legende, kind: image)
#let capture(nom, legende, largeur: 100%) = figure(
  box(stroke: 0.5pt + rgb("#c2c2c2"), image("../captures/" + nom + ".png", width: largeur)),
  caption: legende, kind: image)
#let tab(cols, legende, ..cellules, aligner: left) = figure(caption: legende, kind: table, {
  set text(size: 9.5pt); set par(justify: false, leading: 0.55em)
  table(columns: cols, align: aligner, inset: (x: 6pt, y: 5.5pt),
    stroke: (x, y) => (bottom: 0.5pt + rgb("#d0d5dc")),
    fill: (x, y) => if y == 0 { rgb("#e6eefa") }, ..cellules) })
#let e(corps) = table.header(..corps.map(c => strong(c)))
#let note(corps) = block(width: 100%, inset: (left: 11pt, y: 7pt, right: 9pt), fill: rgb("#f3f7fc"),
  stroke: (left: 2.5pt + bleu), corps)

// ---------------------------------------------------------------- Page de garde
#page(margin: (x: 2.5cm, y: 2.5cm))[
  #set par(justify: false)
  #align(center)[
    #text(12pt)[Université de Sousse \ École Nationale d'Ingénieurs de Sousse \
    Département d'Informatique Appliquée]
    #v(4.2cm)
    #text(13pt, fill: gris)[Rapport de projet de module]
    #v(0.3cm)
    #line(length: 100%, stroke: 1pt + bleu)
    #v(0.35cm)
    #text(29pt, weight: "bold", fill: bleu)[Neo-Sousse 2030]
    #v(0.05cm)
    #text(16pt)[Plateforme intelligente de gestion des données urbaines]
    #v(0.35cm)
    #line(length: 100%, stroke: 1pt + bleu)
    #v(3cm)
    #table(columns: (auto, auto), stroke: none, align: (right, left), inset: 7pt,
      [*Réalisé par*], auteurs, [*Encadré par*], encadrant,
      [*Section*], [IA2], [*Technologies*], [PostgreSQL, Python, Streamlit, Plotly, Docker])
    #v(1fr)
    Année universitaire 2026-2027
  ]
]
#set page(numbering: "1", header: context {
  set text(9pt, fill: gris); [Neo-Sousse 2030 #h(1fr) Rapport de projet]
  v(-6pt); line(length: 100%, stroke: 0.5pt + rgb("#d0d5dc")) })
#counter(page).update(1)

#outline(title: [Table des matières], depth: 2, indent: 1.2em)

= Introduction

== Contexte

La ville imaginaire de *Neo-Sousse 2030* veut mieux gérer ses ressources grâce aux données. Elle possède des capteurs, des équipes de maintenance, des véhicules autonomes et des citoyens volontaires. Chaque domaine produit des informations. Sans base commune, ces informations sont difficiles à comparer.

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
  [Données], [56 990 lignes chargées, dont 51 428 mesures de capteurs sur 60 jours],
  [Qualité], [43 lignes incorrectes détectées et rejetées par l'ETL],
  [Interface], [Un tableau de bord avec 4 indicateurs, 5 onglets et 2 filtres],
  [Performance], [Les cinq questions métiers sont calculées en moins de 1 ms],
  [Tests], [13 tests automatiques, tous réussis])

#note[*Important.* Toutes les données sont *synthétiques* : elles sont produites par un programme. Les résultats montrent que la plateforme fonctionne. Ils ne décrivent pas la vraie ville de Sousse.]

= Vue d'ensemble de la plateforme

== Architecture

La plateforme suit un chemin simple, de gauche à droite. Chaque étape a un seul rôle et un seul fichier principal.

#fig("01_architecture", [Architecture générale : du fichier CSV jusqu'au tableau de bord])

+ *Génération* : un programme Python crée 15 fichiers CSV réalistes.
+ *ETL* : un deuxième programme lit ces fichiers, retire les erreurs et charge le reste dans la base.
+ *Base de données* : PostgreSQL garde les données et vérifie les règles. Les vues SQL calculent les réponses.
+ *Tableau de bord* : Streamlit et Plotly affichent les résultats dans le navigateur.
+ *Rapport quotidien* : un programme écrit chaque jour un bilan de la qualité de l'air.

Le tableau de bord ne lit jamais les fichiers CSV. Il interroge seulement la base. Ainsi, tous les écrans utilisent les mêmes données nettoyées.

== Organisation des fichiers

#tab((1.1fr, 2fr), [Fichiers principaux du projet],
  e(([Fichier], [Rôle])),
  [`sql/01_tables.sql`], [Tables, contraintes, index et règle des deux techniciens],
  [`sql/02_views.sql`], [Vues `q1` à `q5` (questions métiers), `a1` et `a2` (analyses)],
  [`src/generate_data.py`], [Création des données synthétiques],
  [`src/etl.py`], [Extraction, nettoyage et chargement],
  [`src/db.py`], [Connexion à la base, partagée par tous les programmes],
  [`src/daily_report.py`], [Rapport quotidien de qualité de l'air],
  [`dashboard.py`], [Tableau de bord interactif],
  [`tests/test_project.py`], [Tests automatiques],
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
  [Streamlit], [1.69], [Créer la page web du tableau de bord],
  [Plotly], [7.2], [Dessiner les graphiques et les cartes],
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

== Affichage : Streamlit et Plotly

*Streamlit* transforme un programme Python en page web, sans écrire de HTML ni de JavaScript. Il fournit les filtres, les onglets, les indicateurs et les tableaux. Un cache de 60 secondes évite de répéter la même requête.

*Plotly* dessine les graphiques. Ils sont interactifs : on peut zoomer et lire une valeur en passant la souris. Plotly propose aussi des cartes, dont le fond vient de CARTO et OpenStreetMap.

#tab((1.15fr, 1.35fr, 1.7fr), [Fonctions Plotly utilisées dans le tableau de bord],
  e(([Fonction], [Type de graphique], [Utilisation])),
  [`px.density_map`], [Carte thermique], [Zones de pollution],
  [`px.imshow`], [Matrice de chaleur], [PM2.5 par arrondissement et par heure],
  [`px.bar`], [Barres], [Disponibilité des capteurs, corrélation],
  [`px.scatter_map`], [Carte de points], [Position des véhicules])

== Qualité : uv, pytest et Ruff

*uv* installe exactement les mêmes versions des bibliothèques grâce au fichier `uv.lock`. *pytest* vérifie que les règles et les calculs sont corrects. *Ruff* signale les erreurs de style et les oublis dans le code.

== Choix écartés

*TimescaleDB*, une extension de PostgreSQL pour les séries temporelles, est proposée en option par le cahier des charges. Une première version du projet l'utilisait. Elle a été retirée, car un simple index suffit pour environ 50 000 mesures. *React* et *Power BI* étaient aussi possibles. Streamlit a été préféré, car il permet de tout écrire en Python.

= Conception de la base de données

== Diagramme entité-association

Le diagramme de la page suivante contient 13 entités, réparties en quatre domaines : capteurs, maintenance, citoyens et véhicules. L'arrondissement relie les capteurs et les trajets.

Principaux choix de modélisation :

- *Arrondissement* : le cahier des charges ne le décrit pas comme une entité, mais les questions 1 et 2 en ont besoin.
- *Mesure* : elle est nécessaire pour calculer la pollution. Un capteur mesure une seule grandeur, fixée par son type.
- *Validation par IA* : une intervention reçoit un seul verdict. Le verdict et la confiance sont donc de simples attributs.
- *Entités faibles* : une mesure, une position, un trajet ou une préférence de mobilité n'existe pas sans le capteur, le véhicule ou le citoyen dont elle dépend.

#page(flipped: true, margin: (x: 1.4cm, top: 1.9cm, bottom: 1.4cm))[
  #align(center + horizon, fig("02_diagramme_entite_association", [Diagramme entité-association avec les cardinalités (min,max)], largeur: 23.6cm, cadre: false))
]

== Cardinalités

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

== Modèle relationnel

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

== Analyse des redondances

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

== Dépendances fonctionnelles

Une dépendance fonctionnelle *A → B* signifie : si l'on connaît A, on connaît B. Par exemple, l'identifiant d'un capteur donne son type et son statut.

#fig("03_dependances_fonctionnelles", [Graphe des dépendances fonctionnelles de chaque relation])

== Formes normales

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

== Décomposition en BCNF

Le schéma final est déjà en BCNF. L'exemple suivant montre comment les tables de mesures ont été obtenues à partir d'une seule grande relation R.

#fig("04_decomposition_bcnf", [Décomposition de la relation des mesures en trois tables])

Dans R, `sensor_id → type_code` et `type_code → measure, unit` posent problème, car leur partie gauche n'est pas une clé. On sépare donc R en deux étapes. La décomposition est *sans perte* : à chaque étape, la colonne commune est la clé de l'une des deux tables obtenues. Elle *préserve les dépendances* : chacune se vérifie dans une seule table.

= Réalisation de la base de données

== Contraintes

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

== Données synthétiques

Le programme `generate_data.py` crée des données cohérentes. Une graine aléatoire fixe (2026) produit toujours les mêmes tirages ; seules les dates suivent le jour de génération. Voici les principales règles :

- le trafic a deux pics, vers 8 h et 18 h ;
- la pollution suit le trafic avec *une heure de retard* ;
- chaque arrondissement a son propre niveau de pollution ;
- les bacs à déchets se remplissent pendant la journée et sont vidés à 5 h ;
- environ une mesure sur 2 000 est multipliée par 4 pour simuler une anomalie ;
- quelques lignes fausses sont ajoutées pour tester le nettoyage.

#tab((1.6fr, 0.7fr, 1.6fr, 0.7fr), [Nombre de lignes chargées par table], aligner: (left, right, left, right),
  e(([Table], [Lignes], [Table], [Lignes])),
  [sensor_reading], [51 428], [sensor], [36],
  [vehicle_position], [3 600], [vehicle], [12],
  [trip], [720], [technician], [10],
  [intervention_technician], [360], [consultation], [8],
  [participation], [323], [district], [6],
  [citizen_mobility], [199], [sensor_type], [5],
  [intervention], [180], [owner], [3],
  [citizen], [100], [*Total*], [*56 990*])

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

Exemple avec la première question :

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

= Traitement des données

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

Le programme `daily_report.py` calcule, pour le dernier jour complet, la moyenne et le pic de PM2.5 de chaque arrondissement. Il compare la moyenne au seuil de l'OMS (15 µg/m³ sur 24 heures) et compte les mesures anormales. Le résultat est un fichier Markdown. Avec l'option `--schedule`, le rapport est produit chaque jour à 7 h, tant que le programme reste ouvert.

#tab((1.6fr, 1fr, 0.8fr, 1.2fr), [Extrait du rapport du 27 décembre 2026 (µg/m³)], aligner: (left, right, right, left),
  e(([Arrondissement], [Moyenne], [Pic], [Seuil OMS (15)])),
  [Sidi Abdelhamid], [28,8], [57,7], [dépassé],
  [Sousse Medina], [26,7], [48,9], [dépassé],
  [Sousse Jawhara], [21,2], [40,2], [dépassé],
  [Sousse Riadh], [18,1], [39,2], [dépassé],
  [Hammam Sousse], [15,6], [28,9], [dépassé],
  [Akouda], [14,1], [27,5], [respecté])

= Tableau de bord

== Organisation de la page

Le tableau de bord tient sur une seule page. L'interface est en anglais.

- *À gauche*, deux filtres : les arrondissements et la durée de l'historique de pollution (1 à 60 jours).
- *En haut*, quatre indicateurs clés (KPI).
- *Au centre*, cinq onglets : air, capteurs, maintenance, citoyens et véhicules.

#capture("air", [Onglet « Air quality » : indicateurs, carte thermique et matrice de chaleur])

#tab((1.3fr, 0.9fr, 2.2fr), [Les quatre indicateurs clés],
  e(([Indicateur], [Valeur], [Signification])),
  [PM2.5 moyen sur 24 h], [20,7 µg/m³], [Moyenne des arrondissements choisis],
  [Capteurs disponibles], [83 %], [30 capteurs actifs sur 36],
  [Économies de décembre 2026], [19 637 TND], [Interventions prédictives approuvées, toute la ville],
  [CO₂ économisé], [756 kg], [Total des trajets liés aux arrondissements choisis])

== Contenu des onglets

#tab((0.9fr, 1.7fr, 1.7fr), [Contenu de chaque onglet],
  e(([Onglet], [Graphiques], [Tableaux])),
  [Air quality], [Carte thermique, matrice de chaleur, corrélation], [Zones les plus polluées],
  [Sensors], [Disponibilité par arrondissement], [Mesures anormales],
  [Maintenance], [--], [Interventions prédictives du mois, bilan par nature],
  [Citizens], [--], [Les 20 citoyens les plus engagés],
  [Vehicles], [Dernière position des véhicules], [Les 20 meilleurs trajets])

#capture("vehicles", [Onglet « Vehicles » : carte des véhicules et liste des trajets], largeur: 90%)

#capture("maintenance", [Onglet « Maintenance » : interventions prédictives et bilan par nature], largeur: 90%)

= Graphiques et résultats

Ce chapitre explique chaque graphique : *pourquoi* cette forme a été choisie et *ce qu'on peut lire*. Les figures sont faites avec Plotly, à partir des données de la base. Certaines reprennent les graphiques du tableau de bord avec des textes en français ; les autres représentent des résultats que le tableau de bord montre sous forme de tableaux.

== Qualité de l'air

=== Carte thermique

#fig("06_carte_thermique_pollution", [Carte thermique du PM2.5], largeur: 76%)

*Pourquoi cette forme ?* Une carte montre tout de suite *où* se trouve le problème. La couleur va du jaune (faible) au rouge foncé (forte).

*Lecture.* La zone la plus rouge est Sidi Abdelhamid, au sud, avec 28,6 µg/m³ en moyenne. Akouda, au nord, est la zone la moins touchée (13,5 µg/m³).

*Attention.* La couleur mélange les capteurs proches. Le centre de Sousse paraît donc plus rouge, car quatre capteurs y sont voisins. Pour comparer des valeurs exactes, il faut lire les nombres écrits sur la carte.

=== Pollution selon l'heure

#fig("07_pm25_par_heure", [Matrice de chaleur : PM2.5 par arrondissement et par heure], largeur: 84%)

*Pourquoi cette forme ?* Une matrice de chaleur croise deux informations : le lieu (lignes) et l'heure (colonnes). Six courbes sur un même graphique seraient plus difficiles à lire.

*Lecture.* Deux bandes foncées apparaissent, vers 9 h et 19 h. Elles existent dans tous les arrondissements. À Sidi Abdelhamid, la moyenne atteint environ 50 µg/m³ à ces heures.

=== Zones les plus polluées (question 1)

#fig("08_zones_les_plus_polluees", [PM2.5 moyen des dernières 24 heures, vue `q1_polluted_zones`], largeur: 84%)

*Pourquoi cette forme ?* Des barres horizontales triées donnent un classement clair, et les noms longs restent lisibles. La ligne pointillée ajoute un repère : le seuil de l'OMS.

*Lecture.* Sidi Abdelhamid est en tête avec 28,8 µg/m³, presque le double du seuil. Cinq arrondissements sur six dépassent 15 µg/m³. Seul Akouda reste en dessous, avec 13,9 µg/m³.

== Lien entre trafic et pollution

=== Journée moyenne

#fig("10_trafic_et_pollution", [Trafic et PM2.5 au cours d'une journée moyenne], largeur: 84%)

*Pourquoi cette forme ?* Une courbe montre une évolution dans le temps. Le trafic et le PM2.5 n'ont pas la même unité. Chaque série est donc ramenée à un indice, où 100 est son maximum.

*Lecture.* Les deux courbes ont la même forme, mais la pollution arrive plus tard. Le trafic est au plus haut à 8 h et 18 h ; le PM2.5 à 9 h et 19 h.

=== Corrélation selon le décalage

#fig("11_correlation_trafic_pollution", [Corrélation trafic-pollution, vue `a1_traffic_pollution_lag`], largeur: 84%)

*Pourquoi cette forme ?* Cinq barres suffisent pour comparer cinq décalages. La plus haute est plus foncée pour attirer l'œil.

*Lecture.* La corrélation est maximale (0,94) pour un décalage d'une heure. Ce résultat confirme le graphique précédent.

#note[Ce décalage d'une heure a été *placé volontairement* dans les données synthétiques. Le graphique prouve que la requête sait le retrouver. Il ne prouve rien sur la vraie ville.]

== Capteurs

=== Disponibilité (question 2)

#fig("09_disponibilite_capteurs", [Part des capteurs actifs, vue `q2_sensor_availability`], largeur: 84%)

*Pourquoi cette forme ?* L'échelle va de 0 à 100 %. On voit donc à la fois le classement et ce qui manque pour atteindre 100 %.

*Lecture.* Sidi Abdelhamid et Sousse Jawhara ont tous leurs capteurs actifs. Akouda et Sousse Medina sont à 66,7 %. Chaque arrondissement n'a que 6 capteurs : une seule panne fait donc baisser le taux de 16,7 points.

=== Mesures anormales

#fig("12_exemple_anomalie", [Exemple d'anomalie trouvée par la vue `a2_sensor_anomalies`], largeur: 84%)

*Pourquoi cette forme ?* La courbe grise donne la valeur habituelle à chaque heure. La courbe bleue donne la valeur mesurée. L'écart se voit immédiatement.

*Méthode.* La vue calcule un *score z* : le nombre d'écarts-types entre une mesure et la moyenne du même capteur à la même heure. Au-delà de 3, la mesure est anormale. Comparer à la même heure évite de confondre un pic normal de circulation avec une erreur.

*Lecture.* Le capteur indique 125,5 µg/m³ alors que la valeur habituelle est d'environ 31. Son score est de 7,4. Au total, la vue trouve 19 mesures anormales sur 51 428.

== Maintenance (question 4)

#fig("13_cout_interventions", [Coût moyen d'une intervention selon sa nature], largeur: 84%)

*Pourquoi cette forme ?* Il y a seulement trois catégories. Des barres verticales sont simples et directes.

*Lecture.* Une intervention curative coûte en moyenne 1 075 TND, contre 277 TND pour une intervention prédictive, soit presque quatre fois plus. Prévoir une panne coûte donc moins cher que la réparer. Ces coûts sont des hypothèses du générateur.

*Réponse à la question 4.* En décembre 2026, il y a eu *28 interventions prédictives*, dont 25 approuvées par l'IA. Elles ont généré *19 637 TND* d'économies. Le calcul est :

#align(center)[économie = coût curatif moyen pour le même type de capteur − coût réel]

Seules les interventions approuvées sont comptées.

== Citoyens (question 3)

#fig("14_citoyens_engages", [Les dix citoyens les plus engagés, vue `q3_engaged_citizens`], largeur: 84%)

*Pourquoi cette forme ?* Un classement de personnes se lit bien avec des barres horizontales. Le numéro distingue les citoyens qui portent le même nom.

*Lecture.* La première personne a un score de 93,1 sur 100. Ensuite, les scores sont très proches : du quatrième au dixième, l'écart est inférieur à 3 points. Tous ces noms sont fictifs.

== Véhicules autonomes

=== Positions

#fig("15_positions_vehicules", [Dernière position connue des 12 véhicules], largeur: 70%)

*Pourquoi cette forme ?* La position est une information géographique : une carte de points est le choix naturel. Trois couleurs séparent les trois types de véhicules.

*Lecture.* Les 12 véhicules sont surtout regroupés autour du centre de Sousse. La flotte compte 5 navettes, 3 camions-bennes et 4 balayeuses.

=== Meilleurs trajets (question 5)

#fig("16_trajets_co2", [Les dix trajets qui économisent le plus de CO₂, vue `q5_top_trips`], largeur: 70%)

*Lecture.* Les dix premiers trajets relient tous Akouda et Sidi Abdelhamid, les deux arrondissements les plus éloignés. Le meilleur trajet économise 3,16 kg. L'explication est simple : plus le trajet est long, plus l'économie est grande.

=== Effet de l'énergie

#fig("17_co2_par_energie", [CO₂ économisé par trajet selon l'énergie], largeur: 84%)

*Pourquoi cette forme ?* On compare une *moyenne par trajet*, et non un total. En effet, il y a trois fois plus de trajets électriques que de trajets à hydrogène : le total serait trompeur.

*Lecture.* L'hydrogène économise 1,33 kg par trajet, l'électrique 1,20 kg et l'hybride 0,69 kg. Cet ordre vient des émissions supposées : 40, 60 et 110 g de CO₂ par km, contre 180 g pour un véhicule thermique.

= Performance et tests

== Vitesse des requêtes

La table des mesures est la plus grande. Un index sur la date permet de trouver rapidement les dernières 24 heures, sans lire toute la table.

#fig("18_performance_index", [Temps de la requête Q1 avec et sans index], largeur: 84%)

Avec l'index, la requête passe de 6,17 ms à 0,23 ms. Elle est environ *27 fois plus rapide*.

#tab((1.8fr, 1fr), [Temps d'exécution de chaque vue (meilleur de 9 essais)], aligner: (left, right),
  e(([Vue], [Temps])),
  [`q1_polluted_zones`], [0,23 ms],
  [`q2_sensor_availability`], [0,05 ms],
  [`q3_engaged_citizens`], [0,16 ms],
  [`q4_predictive_savings`], [0,13 ms],
  [`q5_top_trips`], [0,61 ms],
  [`a1_traffic_pollution_lag`], [47,97 ms],
  [`a2_sensor_anomalies`], [41,34 ms])

Les vues `a1` et `a2` sont plus lentes, car elles étudient tout l'historique. Elles restent sous 50 ms, ce qui est invisible pour l'utilisateur. Ces temps dépendent de l'ordinateur utilisé.

== Tests automatiques

Les 13 tests ont été exécutés avec pytest et *tous ont réussi*. Ils travaillent dans une transaction annulée à la fin : ils ne modifient donc pas les données.

#tab((1fr, 0.5fr, 2.6fr), [Couverture des tests], aligner: (left, right, left),
  e(([Domaine], [Tests], [Ce qui est vérifié])),
  [ETL], [2], [Chaque type d'erreur est rejeté ; deux chargements donnent le même résultat],
  [Règles métier], [5], [Un intervenant et un validateur, différents et toujours présents],
  [Questions 1 à 5], [5], [Les résultats SQL sont comparés aux données d'origine avec pandas ou Python],
  [Analyses], [1], [Le décalage d'une heure et des anomalies sont bien trouvés])

= Limites et améliorations

#tab((1.5fr, 1.7fr), [Limites actuelles et pistes],
  e(([Limite], [Amélioration possible])),
  [Les données sont synthétiques], [Connecter de vrais capteurs ou des données ouvertes],
  [L'économie d'une intervention est définie par une hypothèse], [Valider la formule avec l'encadrant],
  [Les émissions et les coûts sont supposés], [Utiliser des valeurs publiées et citées],
  [Les positions des arrondissements sont approximatives (Akouda est placé trop au nord)], [Corriger les coordonnées dans le générateur],
  [Dans la carte du tableau de bord, la zone la moins polluée est presque invisible, car l'échelle ne commence pas à 0], [Fixer le début de l'échelle à 0, comme dans ce rapport],
  [Le rapport quotidien s'arrête si le programme est fermé], [Utiliser un planificateur du système],
  [Le tableau de bord affiche des noms de citoyens], [Ajouter des comptes et des droits d'accès avant tout usage réel],
  [Le fond des cartes demande une connexion internet], [Prévoir une connexion pendant la présentation])

= Conclusion <suite>

Le projet répond aux onze tâches du cahier des charges. La base de données contient 15 tables en BCNF, et les règles importantes sont vérifiées par PostgreSQL lui-même. L'ETL nettoie les données et explique chaque rejet. Le tableau de bord présente les résultats avec des graphiques adaptés à chaque question.

Les technologies choisies forment un ensemble simple : *PostgreSQL* pour stocker et calculer, *Python* pour traiter, *Streamlit* et *Plotly* pour montrer, *Docker* pour démarrer facilement. Le projet reste ainsi court, testé et facile à expliquer.

La suite la plus utile serait de remplacer les données synthétiques par de vraies mesures. La structure de la base et les requêtes pourraient rester les mêmes.

#set heading(numbering: none)
= Annexe A : lancer le projet

Il faut installer Docker et uv, puis exécuter ces commandes dans le dossier du projet :

```powershell
Copy-Item .env.example .env              # première fois : choisir un mot de passe
docker compose up -d --wait              # démarre PostgreSQL, crée tables et vues
uv sync                                  # installe les bibliothèques
uv run python -m src.generate_data       # crée les fichiers CSV
uv run python -m src.etl                 # nettoie et charge les données
uv run streamlit run dashboard.py        # ouvre le tableau de bord
```

Autres commandes utiles :

```powershell
uv run python -m src.daily_report        # rapport de qualité de l'air
uv run pytest                            # tests
```

= Annexe B : liste des figures <suite2>

Chaque schéma et chaque graphique existe aussi en fichier PNG séparé, en haute définition, dans le dossier `rapport/graphiques`. Les captures d'écran sont dans `rapport/captures`.

#outline(title: none, target: figure.where(kind: image))
