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

2. Créer le fichier de configuration :

   ```
   copy .env.example .env      (Windows)
   cp .env.example .env        (macOS, Linux)
   ```

3. Lancer la plateforme :

   ```
   docker compose up --build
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
- Guides pratiques : `docs/guides/`
- Architecture : `docs/architecture.md`