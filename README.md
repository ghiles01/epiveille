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
| API backend (documentation) | http://localhost:8080/swagger-ui.html |
| MLflow | http://localhost:5000 |
| Prefect | http://localhost:4200 |
| E-mails de test (mailpit) | http://localhost:8025 |

## Documentation

- Règles de l'équipe : `CONTRIBUTING.md`
- Guides pratiques : `docs/guides/`
- Architecture : `docs/architecture.md`