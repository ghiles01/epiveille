# Dictionnaire des données

Ce document décrit les données de la plateforme : ce que contiennent les sources, le format
commun après collecte, les quatre jeux construits et les tables de la base.

Les parties marquées **proposition** sont des choix de départ : le lot 1 les valide en codant la
collecte, puis met ce document à jour. Une colonne ajoutée ou renommée dans le code doit l'être
ici aussi, dans la même pull request.

## 1. Les sources

### Réseau Sentinelles (médecine générale)

Incidence hebdomadaire des syndromes grippaux vus en médecine générale. Site :
https://www.sentiweb.fr (rubrique Données). Description officielle des fichiers :
https://ns.sentiweb.fr/incidence/csv-schema-v1.json

- Fichier régional : https://www.sentiweb.fr/datasets/all/inc-<indicateur>-RDD.csv (vérifié en
  novembre 2026, environ 1,3 Mo, historique depuis la semaine 1984-S44). `RDD` désigne les régions
  issues de la réforme de 2016 (`REG` : anciennes régions, `PAY` : France métropolitaine).
- La première ligne est un commentaire qui commence par `#` (source et métadonnées en JSON).
- Certaines lignes anciennes n'ont pas de valeur : le connecteur les retire.
- Indicateur 3 : syndrome grippal (voir `data/connectors/sentinelles.py`).
- Encodage du fichier : ISO-8859-1 (et non UTF-8).

| Colonne | Type | Contenu |
|---|---|---|
| `week` | entier | Année × 100 + numéro de semaine ISO, par exemple `202346` |
| `indicator` | entier | Numéro de l'indicateur |
| `inc` | entier | Nombre de cas estimé dans la zone |
| `inc_low`, `inc_up` | entier | Intervalle de confiance à 95 % de `inc` |
| `inc100` | entier | Taux d'incidence estimé, pour 100 000 habitants |
| `inc100_low`, `inc100_up` | entier | Intervalle de confiance à 95 % de `inc100` |
| `geo_insee` | texte | Code INSEE de la zone (code de région) |
| `geo_name` | texte | Nom de la zone, pour l'affichage seulement : ne pas s'en servir comme identifiant |

On utilise `inc100` : un taux est comparable d'une région à l'autre, un nombre de cas ne l'est pas.

### Odissé (Santé publique France : urgences et SOS Médecins)

Jeu régional `grippe-passages-urgences-et-actes-sos-medecin_reg`, page :
https://odisse.santepubliquefrance.fr/explore/dataset/grippe-passages-urgences-et-actes-sos-medecin_reg

Trois indicateurs hebdomadaires, tous âges et pour quatre classes d'âge (0-4, 5-14, 15-64,
65 ans et plus) :

| Indicateur | Définition |
|---|---|
| Passages aux urgences | Passages pour grippe ou syndrome grippal, pour 100 000 passages avec un diagnostic codé |
| Hospitalisations après passage | Hospitalisations après passage pour grippe, pour 100 000 hospitalisations après passage avec un diagnostic renseigné |
| Actes SOS Médecins | Actes pour grippe, pour 100 000 actes SOS Médecins avec un diagnostic renseigné |

À savoir :

- **On prend le jeu régional.** Santé publique France précise que les taux départementaux ne
  s'additionnent pas et ne se moyennent pas.
- La zone est celle de l'établissement d'urgence ou de l'association SOS Médecins, pas celle du
  domicile des patients.
- Les semaines les plus récentes peuvent encore être corrigées. C'est pourquoi chaque collecte est
  conservée telle quelle (instantané, voir plus bas).
- Le jeu couvre aussi l'outre-mer (codes `01` à `06`) : le connecteur ne garde que les 13 régions
  métropolitaines.

Colonnes de l'export CSV (vérifiées en décembre 2026 ; UTF-8 avec BOM, séparateur `;`,
environ 33 000 lignes) :

| Colonne | Type | Contenu |
|---|---|---|
| `date_complet` | date | Lundi de la semaine |
| `semaine` | texte | Déjà au format commun, par exemple `2026-S47` |
| `reglib` | texte | Nom de la région, pour l'affichage seulement |
| `region` | texte | Code INSEE de la région, sur deux chiffres |
| `sursaud_cl_age_gene` | texte | `Tous âges`, `00-04 ans`, `05-14 ans`, `15-64 ans`, `65 ans ou plus` |
| `taux_passages_grippe_sau` | décimal | Passages aux urgences (devient `urgences_taux`) |
| `taux_hospit_grippe_sau` | décimal | Hospitalisations après passage (devient `hospit_taux`) |
| `taux_actes_grippe_sos` | décimal | Actes SOS Médecins (devient `sos_taux`) ; vide si pas de SOS Médecins |

### Données de référence

| Fichier | Contenu |
|---|---|
| `reference/regions.csv` | Les 13 régions métropolitaines : `code` (INSEE 2016), `name`, `neighbors` (codes des régions voisines, séparés par `;`) |
| `reference/school_holidays.csv` | À créer (lot 1) : vacances scolaires par zone et par semaine |

### Jeux de démonstration

Fournis avec scikit-learn, sans téléchargement (`data/demo.py`). Référence à utiliser dans l'API :
`demo:<clé>`.

| Référence | Tâche | Lignes | Cible | Contenu |
|---|---|---|---|---|
| `demo:breast_cancer` | classification | 569 | `diagnostic` (`maligne`, `bénigne`) | 30 mesures de noyaux cellulaires, en anglais (`mean radius`…) |
| `demo:diabetes` | régression | 442 | `progression` | 10 mesures déjà centrées : `age`, `sex`, `bmi`, `bp`, `s1` à `s6` |

## 2. Le format commun après collecte

Chaque source est convertie au même format par son connecteur (`fetch` de
`data/connectors/base.py`). Une ligne = une valeur.

| Colonne | Type | Exemple | Contenu |
|---|---|---|---|
| `region_code` | texte | `84` | Code INSEE 2016 de la région (`reference/regions.csv`) |
| `week` | texte | `2026-S46` | Année ISO, `-S`, numéro de semaine sur deux chiffres |
| `indicator` | texte | `urgences_taux` | Voir la liste ci-dessous |
| `age_group` | texte | `65+` | `tous`, `0-4`, `5-14`, `15-64`, `65+` |
| `value` | décimal | `312.5` | Taux pour 100 000 |

Codes d'indicateur :

| `indicator` | Source | Classes d'âge |
|---|---|---|
| `sentinelles_inc100` | Sentinelles, `inc100` de l'indicateur 3 | `tous` seulement |
| `urgences_taux` | Odissé, passages aux urgences | toutes |
| `hospit_taux` | Odissé, hospitalisations après passage | toutes |
| `sos_taux` | Odissé, actes SOS Médecins | toutes |

Conversion de la semaine Sentinelles : `202346` → `2023-S46`.

Une **saison** va de la semaine 40 à la semaine 15 de l'année suivante. Elle est nommée par ses
deux années, par exemple `2025-2026`. L'hiver 2020-2021, quasiment sans grippe à cause des mesures
contre la COVID-19, est marqué comme atypique.

## 3. Les quatre jeux construits sur l'épidémie

Construits à partir des observations par `data/epidemic/` (lot 1). Ils n'utilisent que les données
connues à la date de calcul (`as_of`) : aucune information du futur.

### Table de prévision (`forecast_table.py`)

Une ligne = une région, une semaine t et une classe d'âge. Les variables décrivent ce qu'on sait
en semaine t ; les cibles sont ce qu'il faudra prédire. Indicateur suivi par défaut :
`urgences_taux`. Les cibles des dernières semaines sont vides : ce sont les lignes à prédire.

| Colonne | Contenu |
|---|---|
| `region_code`, `week`, `age_group` | Identifiants |
| `season`, `week_of_season` | Saison (`2025-2026`) et position dans la saison (1 = semaine 40) |
| `week_of_year` | Numéro de la semaine dans l'année |
| `in_season` | Vrai entre la semaine 40 et la semaine 15 |
| `atypical_season` | Vrai pour 2020-2021 (quasiment pas de grippe) |
| `urgences_taux`, `hospit_taux`, `sos_taux` | Valeurs de la semaine t, pour la classe d'âge de la ligne |
| `sentinelles_inc100` | Valeur Sentinelles de la semaine t (tous âges, la même pour chaque classe d'âge) |
| `<indicateur>_lag1` … `_lag3` | Valeurs des semaines t-1 à t-3 ; vides si la semaine manque |
| `trend_2w` | Évolution relative de l'indicateur suivi entre t-2 et t |
| `neighbors_mean` | Moyenne de l'indicateur suivi dans les régions voisines, semaine t |
| `target_h1`, `target_h2` | À prédire : l'indicateur suivi en t+1 et t+2 |

Prévus ensuite : vacances scolaires, phase de l'épidémie (lot 3, `ml/forecasting/phase.py`).

### Profils de saisons (`season_profiles.py`)

Une ligne = une région, une saison. Sert au clustering. Indicateur par défaut :
`sentinelles_inc100`, connu depuis 1984. Les semaines sont des positions dans la saison
(1 = semaine 40).

Pas de seuil épidémique absolu : la **période épidémique** est l'ensemble des semaines où
l'indicateur dépasse la moitié de son pic (« largeur à mi-hauteur »).

| Colonne | Contenu |
|---|---|
| `region_code`, `season` | Identifiants |
| `complete` | Faux pour la saison en cours ou une saison trop peu observée (moins de 20 semaines) |
| `atypical` | Vrai pour 2020-2021 |
| `weeks_observed` | Nombre de semaines de saison connues |
| `peak_value`, `peak_week` | Hauteur et position du pic |
| `start_week`, `end_week`, `duration_weeks` | Début, fin et durée de la période épidémique |
| `rise_weeks`, `fall_weeks` | Semaines du début au pic, puis du pic à la fin |
| `total` | Somme de l'indicateur sur la saison |
| `ratio_0_4`, `ratio_65_plus` | Urgences pour grippe chez les 0-4 ans et les 65 ans et plus, rapportées à tous âges (moyenne de saison) ; vides avant Odissé |

### Courbes de saisons (`season_curves.py`)

Une ligne = une région, une saison. Colonnes `w01` à `w29` : la valeur de chaque semaine, de la
semaine 40 à la semaine 15 suivante, divisée par le pic de la saison. `w29` n'existe que si
l'année de départ compte 53 semaines. Aussi : `complete`, `atypical`, `peak_value`. Sert au
clustering de séries et à la recherche de saisons semblables.

### Table des événements (`events.py`)

Une ligne = une région, une semaine de saison (S40 à S15), connue à la date `as_of`. Sert aux
règles d'association (lot 4).

| Colonne | Contenu |
|---|---|
| `region_code`, `week`, `season` | La région, la semaine et sa saison |
| `next_known` | Faux pour la dernière semaine connue : la semaine suivante n'est pas encore là |
| `events` | La liste des événements de la semaine (liste vide possible) |

Les événements (seuils par défaut, modifiables avec le paramètre `thresholds`) :

| Événement | Quand |
|---|---|
| `sentinelles_hausse`, `urgences_hausse`, `sos_hausse` | Valeur > semaine précédente × 1,2 |
| `…_forte_hausse` | Valeur > semaine précédente × 1,5 |
| `…_baisse` | Valeur < semaine précédente × 0,8 |
| `urgences_0_4_eleve` | Urgences des 0-4 ans ≥ 2 × urgences tous âges |
| `urgences_65_eleve` | Urgences des 65 ans et plus ≥ urgences tous âges |
| `en_epidemie` | Sentinelles ≥ seuil de la région : le 75e centile de ses semaines de saison des saisons **précédentes** (au moins 3 saisons, sinon pas de seuil) |
| `debut_epidemie` | `en_epidemie` cette semaine, pas la semaine précédente |
| `voisine_en_epidemie` | Une région voisine est `en_epidemie` la même semaine |
| `fin_decembre`, `janvier` | Semaines 51 à 53, semaines 1 à 4 |
| `debut_saison`, `fin_saison` | 8 premières semaines de la saison, 20e semaine et après |
| `suivante_…` | Un événement observé la semaine suivante (pas le calendrier) |

Les hausses et baisses ne sont pas calculées si la semaine précédente manque ou vaut zéro. Le
seuil d'épidémie est une simplification : Sentinelles publie son propre seuil, calculé par
régression périodique.

## 4. Les tables de la base

### Schéma `app` (backend, Flyway)

**`app.users`**, les comptes (migration `V2__create_users.sql`) :

| Colonne | Type | Contenu |
|---|---|---|
| `id` | bigint | Identifiant |
| `email` | varchar(255), unique | Adresse de connexion, en minuscules |
| `password_hash` | varchar(255) | Empreinte bcrypt du mot de passe, jamais le mot de passe |
| `full_name` | varchar(255) | Nom affiché |
| `role` | varchar(20) | `USER`, `EXPERT` ou `ADMIN` |
| `enabled` | boolean | Faux : le compte ne peut plus se connecter |
| `created_at` | timestamptz | Date de création |

À venir (lot 5) : alertes, conversations avec l'assistant, avis, bulletins.

### Schéma `ml` (ml-service, Alembic)

**`ml.snapshots`**, une collecte d'une source, jamais écrasée (`db/models/snapshots.py`) :

| Colonne | Type | Contenu |
|---|---|---|
| `id` | integer | Identifiant |
| `source` | varchar(40) | `sentinelles` ou `odisse` |
| `as_of` | date | Date « de la plateforme » de la collecte (`clock.today()`) |
| `collected_at` | timestamptz | Date et heure réelles de la collecte |
| `row_count` | integer | Nombre d'observations |
| `sha256` | varchar(64) | Empreinte du fichier brut : un fichier identique n'est pas réenregistré |
| `raw_gzip` | bytea | Le fichier brut tel que publié, compressé |

**`ml.observations`**, les valeurs au format commun (section 2), une ligne par instantané, région,
semaine, indicateur et classe d'âge (`db/models/observations.py`) : `snapshot_id`, `region_code`,
`week`, `indicator`, `age_group`, `value`.

Pour savoir ce qui était connu à une date : `latest_snapshot(session, source, as_of=…)`
(`db/repositories/observations.py`).

**`ml.signals`**, les signaux de veille classés chaque semaine (T18, `db/models/signals.py`),
une ligne par adresse :

| Colonne | Type | Contenu |
|---|---|---|
| `url` | varchar(2000), unique | Adresse de l'article ou des données météo ; un signal revu n'est pas réenregistré |
| `source` | varchar(40) | `spf_actualites`, `spf_communiques`, `franceinfo_sante`, `google_actualites_grippe`, `meteo` |
| `kind` | varchar(20) | `actualite` ou `meteo` |
| `published_on` | date | Date de publication (date de collecte si la source n'en donne pas) |
| `first_seen` | date | Date « de la plateforme » de la première collecte : c'est elle qui dit ce qui était connu |
| `title`, `summary` | text | Titre, et résumé sans HTML (1 000 caractères au plus) |
| `region_code` | varchar(3) | Région citée, ou vide pour un signal national |
| `probability` | float | Probabilité d'être pertinent, donnée par le classifieur |
| `relevant` | boolean | Pertinent pour la grippe (probabilité au-dessus du seuil) |
| `classifier` | varchar(80) | Qui a classé : `bilstm:<run MLflow>` ou `mots-cles` |

Pour relire ce qui était connu à une date : `known_signals(session, as_of, …)`
(`db/repositories/signals.py`). Le jeu étiqueté du classifieur est
`reference/veille_signaux_etiquetes.csv` (`title`, `label`, `label_source`, `source`).

Tables prévues ensuite :

| Fichier du modèle | Contenu | Lot |
|---|---|---|
| `runs.py` | Chaque entraînement ou analyse : type, réglages, statut, run MLflow | 3 |
| `results.py` | Prévisions, groupes, règles, anomalies, liés à un run | 3, 4 |
| `metrics.py` | Historique de l'erreur, de la dérive et de la stabilité | 3 |

## 5. Les fichiers produits

Rangés sous `STORAGE_DIR` (par défaut `/data/storage`), toujours à travers `storage/files.py`.
Exemple : une version d'un jeu de données est dans `datasets/<id>/v<version>.parquet`.
Le volume Docker `ml-storage` est monté dans `/data/storage` pour `ml-service` et le
`worker`. Les fichiers sont conservés lors de la recréation des conteneurs.
La commande `docker compose down -v` supprime les volumes du projet et leurs données.
