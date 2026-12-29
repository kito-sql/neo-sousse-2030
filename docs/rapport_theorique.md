# Smart City Analytics Platform : partie théorique

| | |
| --- | --- |
| Établissement | Université de Sousse, ENISo, Département d'Informatique Appliquée |
| Section | IA2, année universitaire 2026-2027 |
| Auteur(s) | `[Nom(s) de l'étudiant / binôme]` |
| Encadrant(s) | `[Nom de l'enseignant / encadrant]` |

Les identifiants SQL sont en anglais. Le schéma complet se trouve dans [`sql/01_tables.sql`](../sql/01_tables.sql).

## 1. Modélisation conceptuelle

```mermaid
erDiagram
    DISTRICT ||--o{ SENSOR : "localise"
    OWNER ||--o{ SENSOR : "possède"
    SENSOR_TYPE ||--o{ SENSOR : "catégorise"
    SENSOR ||--o{ SENSOR_READING : "mesure"
    SENSOR ||--o{ INTERVENTION : "subit"
    INTERVENTION }o--|{ TECHNICIAN : "mobilise (rôle)"
    CITIZEN ||--o{ CITIZEN_MOBILITY : "préfère"
    CITIZEN }o--o{ CONSULTATION : "participe"
    VEHICLE ||--o{ TRIP : "effectue"
    VEHICLE ||--o{ VEHICLE_POSITION : "émet"
    DISTRICT ||--o{ TRIP : "origine"
    DISTRICT ||--o{ TRIP : "destination"

    DISTRICT { int district_id PK
        string name
        float latitude
        float longitude }
    OWNER { int owner_id PK
        string owner_type
        string name
        string address
        string phone
        string email }
    SENSOR_TYPE { string type_code PK
        string measure
        string unit }
    SENSOR { uuid sensor_id PK
        float latitude
        float longitude
        string status
        date installed_on }
    SENSOR_READING { datetime ts PK
        float value }
    INTERVENTION { int intervention_id PK
        datetime performed_at
        string nature
        int duration_min
        decimal cost_tnd
        decimal co2_reduction_kg
        string ai_verdict
        decimal ai_confidence }
    TECHNICIAN { int technician_id PK
        string name
        string certification }
    CITIZEN { int citizen_id PK
        string name
        string address
        string phone
        string email
        decimal engagement_score }
    CITIZEN_MOBILITY { string mode PK }
    CONSULTATION { int consultation_id PK
        string title
        date held_on }
    VEHICLE { string license_plate PK
        string vehicle_type
        string energy }
    VEHICLE_POSITION { datetime ts PK
        float latitude
        float longitude }
    TRIP { datetime started_at PK
        int duration_min
        decimal co2_saved_kg }
```

`SENSOR_READING`, `VEHICLE_POSITION`, `TRIP` et `CITIZEN_MOBILITY` sont des entités faibles : leur identifiant est complété par celui du capteur, du véhicule ou du citoyen.

Choix de modélisation :

- **Arrondissement** : le cahier des charges ne le décrit pas comme entité, mais les questions 1 et 2 l'exigent.
- **Mesures** : elles sont nécessaires pour déterminer les zones les plus polluées. Un capteur produit une seule grandeur, fixée par son type (PM2.5 pour la qualité de l'air).
- **Validation IA** : une intervention reçoit un seul verdict ; ce sont donc des attributs de l'intervention.
- **Position** : elle répond à la phrase « chaque véhicule est suivi en temps réel ».

## 2. Cardinalités et contraintes

| Association | Cardinalités (min, max) | Justification |
| --- | --- | --- |
| Arrondissement – Capteur | (0,N) – (1,1) | Un capteur est installé à un seul endroit ; un arrondissement peut ne pas en avoir. |
| Propriétaire – Capteur | (0,N) – (1,1) | Municipalité ou partenaire privé, un seul propriétaire par capteur. |
| Type – Capteur | (0,N) – (1,1) | Un capteur a exactement un type. |
| Capteur – Mesure | (0,N) – (1,1) | Un capteur neuf n'a pas encore de mesure. |
| Capteur – Intervention | (0,N) – (1,1) | Une intervention porte sur un seul capteur. |
| Intervention – Technicien | **(2,N)** – (0,N) | Au moins deux techniciens : l'un intervient, l'autre valide. |
| Citoyen – Mode de mobilité | (0,N) – (1,1) | Les préférences sont multiples et facultatives. |
| Citoyen – Consultation | (0,N) – (0,N) | Historique de participation. |
| Véhicule – Trajet | (0,N) – (1,1) | Un trajet est effectué par un seul véhicule. |
| Véhicule – Position | (0,N) – (1,1) | Suivi dans le temps. |
| Arrondissement – Trajet (origine, destination) | (0,N) – (1,1) | Deux associations distinctes ; origine et destination sont différentes. |

Contraintes que les cardinalités n'expriment pas toutes :

| Règle | Mise en œuvre |
| --- | --- |
| Un technicien ne valide pas sa propre intervention | Clé primaire `(intervention_id, technician_id)` |
| Au moins un intervenant et un validateur | Trigger différé `check_two_technicians`, vérifié au `COMMIT` |
| Technicien certifié | `certification NOT NULL` |
| Listes de valeurs (type, statut, nature, énergie…) | `CHECK … IN (…)` |
| Mesures, coûts et durées valides, score entre 0 et 100 | `CHECK` |

## 3. Modèle relationnel

Clé primaire en **gras**, clé étrangère précédée de `#`.

- district (**district_id**, name, latitude, longitude)
- owner (**owner_id**, owner_type, name, address, phone, email)
- sensor_type (**type_code**, measure, unit)
- sensor (**sensor_id**, #type_code, #owner_id, #district_id, latitude, longitude, status, installed_on)
- sensor_reading (**#sensor_id, ts**, value)
- technician (**technician_id**, name, certification)
- intervention (**intervention_id**, #sensor_id, performed_at, nature, duration_min, cost_tnd, co2_reduction_kg, ai_verdict, ai_confidence)
- intervention_technician (**#intervention_id, #technician_id**, role)
- citizen (**citizen_id**, name, address, phone, email, engagement_score)
- citizen_mobility (**#citizen_id, mode**)
- consultation (**consultation_id**, title, held_on)
- participation (**#citizen_id, #consultation_id**)
- vehicle (**license_plate**, vehicle_type, energy)
- vehicle_position (**#license_plate, ts**, latitude, longitude)
- trip (**#license_plate, started_at**, #origin_id, #destination_id, duration_min, co2_saved_kg)

## 4. Analyse des redondances

| Redondance possible | Solution |
| --- | --- |
| Coordonnées du propriétaire répétées sur chaque capteur | Table `owner` |
| Unité de mesure répétée sur chaque mesure | Table `sensor_type` |
| Arrondissement répété sur chaque mesure ou intervention | Obtenu par jointure avec `sensor` |
| Heure de fin en plus du début et de la durée | Non stockée : début + durée |
| Taux de disponibilité, nombre de participations, économie des interventions prédictives | Calculés dans les vues |
| Liste des modes de mobilité dans une seule colonne | Table `citizen_mobility` (1FN) |

Redondances apparentes conservées :

- `sensor.district_id` pourrait se déduire des coordonnées, mais il faudrait connaître les contours géographiques des arrondissements, qui ne sont pas dans la base.
- `trip.co2_saved_kg` et `citizen.engagement_score` sont demandés par le cahier des charges et ne sont pas calculables à partir des autres données stockées.

## 5. Dépendances fonctionnelles

Couverture minimale. Chaque ligne regroupe des dépendances à un seul attribut à droite.

| Relation | Dépendances |
| --- | --- |
| district | district_id → name, latitude, longitude ; name → district_id |
| owner | owner_id → owner_type, name, address, phone, email |
| sensor_type | type_code → measure, unit |
| sensor | sensor_id → type_code, owner_id, district_id, latitude, longitude, status, installed_on |
| sensor_reading | (sensor_id, ts) → value |
| technician | technician_id → name, certification |
| intervention | intervention_id → sensor_id, performed_at, nature, duration_min, cost_tnd, co2_reduction_kg, ai_verdict, ai_confidence |
| intervention_technician | (intervention_id, technician_id) → role |
| citizen | citizen_id → name, address, phone, email, engagement_score ; email → citizen_id |
| citizen_mobility | aucune dépendance non triviale |
| consultation | consultation_id → title, held_on |
| participation | aucune dépendance non triviale |
| vehicle | license_plate → vehicle_type, energy |
| vehicle_position | (license_plate, ts) → latitude, longitude |
| trip | (license_plate, started_at) → origin_id, destination_id, duration_min, co2_saved_kg |

```mermaid
graph LR
    R["(sensor_id, ts)"] --> value
    S[sensor_id] --> T[type_code] --> U[measure, unit]
    S --> O[owner_id] --> OA[owner_type, name, address, phone, email]
    S --> D[district_id] --> DA[name, latitude, longitude]
    S --> SA[latitude, longitude, status, installed_on]
    I[intervention_id] --> S
    I --> IA[performed_at, nature, duration_min, cost_tnd, co2_reduction_kg, ai_verdict, ai_confidence]
    IT["(intervention_id, technician_id)"] --> role
    TE[technician_id] --> TEA[name, certification]
    C[citizen_id] --> CA[name, address, phone, email, engagement_score]
    CO[consultation_id] --> COA[title, held_on]
    TR["(license_plate, started_at)"] --> TRA[origin_id, destination_id, duration_min, co2_saved_kg]
    VP["(license_plate, ts)"] --> VPA[latitude, longitude]
    V[license_plate] --> VA[vehicle_type, energy]
```

## 6. Clés et identifiants

| Table | Clé primaire | Clés étrangères |
| --- | --- | --- |
| district | district_id | |
| owner | owner_id | |
| sensor_type | type_code | |
| sensor | sensor_id (UUID) | type_code, owner_id, district_id |
| sensor_reading | sensor_id, ts | sensor_id |
| technician | technician_id | |
| intervention | intervention_id | sensor_id |
| intervention_technician | intervention_id, technician_id | intervention_id, technician_id |
| citizen | citizen_id | |
| citizen_mobility | citizen_id, mode | citizen_id |
| consultation | consultation_id | |
| participation | citizen_id, consultation_id | citizen_id, consultation_id |
| vehicle | license_plate | |
| vehicle_position | license_plate, ts | license_plate |
| trip | license_plate, started_at | license_plate, origin_id → district, destination_id → district |

`district.name` et `citizen.email` sont des clés candidates (`UNIQUE`).

## 7. Formes normales

- **1FN** : tous les attributs sont atomiques ; les attributs multivalués (mobilité, participations) ont leur propre table.
- **2FN** : les attributs non clés des tables à clé composée dépendent de la clé entière. Une mesure, par exemple, dépend du capteur **et** de l'instant.
- **3FN** : aucun attribut non clé ne dépend d'un autre attribut non clé.
- **BCNF** : dans chaque dépendance de la section 5, la partie gauche est une clé candidate.

| Table | Forme normale | Justification |
| --- | --- | --- |
| district, citizen | BCNF | Deux clés candidates, seules parties gauches des dépendances |
| owner, sensor_type, sensor, technician, intervention, consultation, vehicle | BCNF | Une clé simple, seule partie gauche |
| sensor_reading, intervention_technician, vehicle_position, trip | BCNF | Clé composée, dépendance totale, seule partie gauche |
| citizen_mobility, participation | BCNF | Tous les attributs appartiennent à la clé |

## 8. Décomposition BCNF

Le schéma final est déjà en BCNF : aucune décomposition supplémentaire n'est nécessaire. Voici celle qui a conduit aux tables de mesures. Relation de départ :

R (sensor_id, ts, value, type_code, measure, unit)

- F = { (sensor_id, ts) → value ; sensor_id → type_code ; type_code → measure, unit }
- Clé candidate : (sensor_id, ts).
- `sensor_id → type_code` viole la 2FN et `type_code → measure, unit` viole la 3FN ; aucune des deux parties gauches n'est une clé, donc R n'est pas en BCNF.

Décomposition :

1. Selon `type_code → measure, unit` : **R1 (type_code, measure, unit)** et R' (sensor_id, ts, value, type_code).
2. Selon `sensor_id → type_code` : **R2 (sensor_id, type_code)** et **R3 (sensor_id, ts, value)**.

R1, R2 et R3 correspondent à `sensor_type`, `sensor` et `sensor_reading`.

- **Sans perte** : à chaque étape, l'attribut commun est la clé de l'une des deux relations obtenues.
- **Dépendances préservées** : chaque dépendance de F se vérifie dans une seule table.
