# EpiVeille

Plateforme de data mining et d'IA qui explore, prévoit, regroupe et explique les épidémies hivernales, et qui s'améliore au fil des semaines.

Projet Machine Learning & MLOps — M2 Data Science, Université Claude Bernard Lyon 1.

> La plateforme est en cours de construction : les services sont ajoutés au fil des étapes.

## Prérequis

- Git
- Docker Desktop, moteur démarré
- VS Code (conseillé), avec l'extension EditorConfig

## Démarrage

1. Cloner le dépôt :

   ```
   git clone https://github.com/ghiles01/epiveille.git
   cd epiveille
   ```

2. Créer le fichier de configuration, puis y mettre vos mots de passe
   (détails : `docs/guides/01_premiere_installation.md`) :

   ```
   copy .env.example .env      (Windows)
   cp .env.example .env        (macOS, Linux)
   ```

3. Lancer la plateforme (10 à 20 minutes la première fois), puis vérifier l'état des services :

   ```
   docker compose up -d --build
   docker compose ps
   ```

## Adresses

| Service | Adresse |
|---|---|
| Interface | http://localhost:3000 |
| API backend | http://localhost:8080 |
| API ml-service (documentation interactive) | http://localhost:8000/docs |
| MLflow | http://localhost:5000 |
| Prefect | http://localhost:4200 |
| E-mails de test (mailpit) | http://localhost:8025 |

Si un port est déjà utilisé par un autre programme (`port is already allocated`), changez-le
dans `.env`, par exemple `FRONTEND_PORT=13000` ou `BACKEND_PORT=18080` : l'adresse de
l'interface devient alors http://localhost:13000. Voir le guide 01, étape 4.

## Tests

Les tests tournent dans les conteneurs : rien à installer sur votre machine.
Plateforme démarrée (`docker compose up -d`), depuis le dossier du projet :

| Partie | Commande |
|---|---|
| ml-service | `docker compose exec ml-service pytest` |
| ml-service, présentation du code | `docker compose exec ml-service ruff check .` |
| backend | `docker compose run --rm backend-tests` |
| frontend | `docker compose exec frontend npm run lint` |
| frontend, construction | `docker compose exec frontend npm run build` |

À chaque push sur `main` et à chaque pull request, GitHub lance les mêmes vérifications
(onglet **Actions** du dépôt, fichier `.github/workflows/ci.yml`). Une croix rouge indique
ce qui a échoué : cliquez dessus pour lire le message.

Après une modification de l'API de ml-service, régénérer les contrats : voir `contracts/README.md`.

## Documentation

- Règles de l'équipe : `CONTRIBUTING.md`
- Guides pratiques, à commencer par l'installation : `docs/guides/README.md`
- Architecture : `docs/architecture.md`
- Les données : `docs/data_dictionary.md`
- Contrats des API : `contracts/README.md`


## agent-service : les agents IA

Depuis décembre 2026, EpiVeille compte **10 services**. Le 10e, `agent-service`, contient la
logique des agents IA, en Python avec **LangGraph**.

| Service | Techno | Rôle | Port sur ta machine |
|---|---|---|---|
| agent-service | FastAPI + LangGraph (Python) | Agents IA : comprend la question du médecin, appelle les outils (routes de ml-service), répond avec graphiques et explications | 8100 (`/docs` pour tester) |

Chemin d'une question : navigateur → React → Spring Boot (JWT, rôle, historique) →
**agent-service** (LangGraph) → ml-service (calculs) et sandbox (code Python).

Après un `git pull` qui ajoute ce service, ajoute dans ton `.env` :

    AGENT_SERVICE_URL=http://agent-service:8100
    GROQ_API_KEY=ta-cle-gratuite-de-console.groq.com

puis `docker compose up -d --build`. Détails : `agent-service/README.md` et
`docs/guides/13_ajouter_un_agent.md`.


## Sans installer Docker : GitHub Codespaces

Si votre PC est trop lent ou manque de place, lancez tout le projet dans le cloud de GitHub,
gratuitement (compte étudiant) : bouton vert **Code**, onglet **Codespaces**, **New with options**,
machine **4-core**. Les 10 services démarrent tout seuls ; le site peut être ouvert par un lien
public pendant les démos.

Mode d'emploi complet : [`.devcontainer/README.md`](.devcontainer/README.md)
(premier démarrage, chargement des données, mot de passe, lien public, arrêt).
