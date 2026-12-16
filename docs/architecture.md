# Architecture d'EpiVeille

EpiVeille est composée de dix services Docker, décrits dans `docker-compose.yml`.
Une seule commande les démarre tous : `docker compose up -d`.

## Les services

```mermaid
flowchart LR
    nav([Navigateur])

    subgraph public[Réseau public]
        fe[frontend<br/>React + Vite]
        be[backend<br/>Spring Boot]
    end

    subgraph internal[Réseau internal]
        ml[ml-service<br/>FastAPI]
        wk[worker<br/>flows Prefect]
        db[(db<br/>PostgreSQL)]
        mlf[mlflow]
        pf[prefect]
        mail[mailpit]
    end

    subgraph sandbox_net[Réseau sandbox-net, sans Internet]
        sb[sandbox<br/>code Python]
    end

    nav --> fe
    fe -- "/api" --> be
    be --> ml
    be --> db
    be --> mail
    ml --> db
    ml --> mlf
    ml --> pf
    ml --> sb
    wk --> db
    wk --> mlf
    wk --> pf
    wk -- "/internal/events" --> be
```

| Service | Rôle | Technologie | Dossier | Adresse sur votre machine |
|---|---|---|---|---|
| `frontend` | L'interface | React, TypeScript, Vite | `frontend/` | http://localhost:3000 |
| `backend` | Comptes, droits, alertes, agent, relais vers ml-service | Java 21, Spring Boot 4 | `backend/` | http://localhost:8080 |
| `ml-service` | Calculs : données, modèles, analyses | Python 3.12, FastAPI | `ml-service/` | http://localhost:8000/docs |
| `worker` | Calculs planifiés et longs (flows) | Prefect, même code que ml-service | `ml-service/src/epiveille_ml/flows/` | — |
| `db` | La base de données | PostgreSQL 17 | `infra/db/` | port 15432 |
| `mlflow` | Suivi des entraînements et des modèles | MLflow | `infra/mlflow/` | http://localhost:5000 |
| `prefect` | Planification et suivi des flows | Prefect | — | http://localhost:4200 |
| `sandbox` | Exécution isolée de code Python écrit par l'utilisateur ou l'agent | Python | `sandbox/` | — (aucun port ouvert) |
| `mailpit` | Faux serveur d'e-mails, pour voir les e-mails envoyés | Mailpit | — | http://localhost:8025 |

Les ports peuvent être changés dans `.env` (`FRONTEND_PORT`, `BACKEND_PORT`, etc.).
Les ports de votre machine ne sont ouverts que pour vous (`127.0.0.1`) : personne d'autre
sur le réseau n'y a accès.

## Qui parle à qui

- Le **navigateur** ne parle qu'au **frontend**. Les appels à `/api/…` sont relayés au **backend**
  (proxy de Vite, `frontend/vite.config.ts`).
- Le **backend** vérifie l'utilisateur (jeton JWT) et ses droits, puis répond lui-même ou relaie
  à **ml-service**. Il ne calcule rien.
- **ml-service** calcule, lit et écrit la base (schéma `ml`), enregistre les entraînements dans
  **MLflow** et lance les flows longs via **Prefect**.
- Le **worker** exécute les flows. À la fin d'un flow, il prévient le backend
  (`POST /internal/events`, protégé par `INTERNAL_API_TOKEN`).
- Le **sandbox** n'est joignable que par ml-service, sur un réseau sans accès à Internet
  (`sandbox-net`). Il tourne en lecture seule, sans droits, avec mémoire et processeur limités.

## La base de données

Un seul serveur PostgreSQL, rangé ainsi :

| Base / schéma | Contenu | Géré par |
|---|---|---|
| base `epiveille`, schéma `app` | comptes, alertes, conversations, rapports | backend, migrations **Flyway** (`backend/src/main/resources/db/migration/`) |
| base `epiveille`, schéma `ml` | données collectées, résultats des calculs | ml-service, migrations **Alembic** (`ml-service/migrations/`) |
| base `mlflow` | suivi des entraînements | MLflow |
| base `prefect` | état des flows | Prefect |

Le compte `epiveille_readonly` (variable `DB_READONLY_USER`) ne peut que **lire** le schéma `ml`.
Les requêtes SQL écrites par les utilisateurs ou par l'agent passent par lui : même si un
contrôle laissait passer une requête dangereuse, la base la refuserait.

Les bases et le compte en lecture seule sont créés par `infra/db/init.sh`, une seule fois,
quand le volume de la base est vide.

## Deux façons de calculer

### Calcul court : la réponse attend le résultat

Exemple de l'étape 7 : l'entraînement sur un jeu de démonstration.

```mermaid
sequenceDiagram
    participant I as Interface
    participant B as backend
    participant M as ml-service
    participant F as MLflow
    I->>B: POST /api/training (jeton JWT)
    B->>B: vérifie l'utilisateur, ajoute requestedBy
    B->>M: POST /training
    M->>M: charge, sépare, entraîne, mesure
    M->>F: run : réglages, mesures, modèle
    M-->>B: résultat (mesures, matrice, run MLflow)
    B-->>I: résultat
```

### Calcul long : tâche de fond

Pour les gros jeux, le mode automatique, le clustering ou les règles : l'interface demande le
calcul, reçoit un identifiant, puis vient lire le résultat plus tard.

```mermaid
sequenceDiagram
    participant I as Interface
    participant B as backend
    participant M as ml-service
    participant P as Prefect
    participant W as worker
    I->>B: POST /api/analyses
    B->>M: POST /analyses
    M->>P: lance le flow analysis-job
    M-->>B: 202 + identifiant de la tâche
    B-->>I: identifiant
    P->>W: exécute analysis-job
    W->>W: calcule, enregistre (base, MLflow)
    W->>B: POST /internal/events (analyse terminée)
    I->>B: GET /api/analyses/{id}
    B-->>I: résultat
```

## Le cycle hebdomadaire

Le flow `weekly-cycle` (`flows/weekly.py`) fait vivre la plateforme chaque semaine :

1. collecter les nouvelles données (un instantané daté, jamais écrasé) ;
2. contrôler leur qualité, et s'arrêter en cas de problème ;
3. prévoir avec le modèle **champion** ;
4. analyser : anomalies, saisons semblables, règles déclenchées ;
5. comparer les prévisions passées aux vraies valeurs ;
6. surveiller l'erreur, la dérive et la stabilité ;
7. réentraîner si les seuils de `config/settings.yaml` sont dépassés : le nouveau modèle
   (**challenger**) ne remplace le champion que s'il fait mieux (`lifecycle/promotion.py`) ;
8. prévenir le backend, qui prépare les alertes et le bulletin.

## Les principes

| Principe | Où | Pourquoi |
|---|---|---|
| Un registre unique des algorithmes, rempli par `@register` | `core/registry.py` | Ajouter un algorithme ne touche qu'un fichier. L'API, le backend et l'interface le voient seuls. |
| JSON en camelCase | `api/schemas/common.py` (`ApiModel`) | Mêmes noms en Python (JSON), Java et TypeScript. |
| Contrat d'API vérifié | `contracts/` | Un champ changé côté Python fait échouer les tests Java et la génération des types TypeScript. |
| Le non-codé répond 501 | `core/errors.py`, `common/Todo.java` | Le squelette fonctionne de bout en bout ; l'interface dit ce qui manque et quel lot s'en occupe. |
| Date de la plateforme maîtrisée | `core/clock.py` | Permet de rejouer une saison passée, semaine par semaine (flow `replay`). |
| Recette de prétraitement enregistrée avec le modèle | `preprocessing/recipe.py` | Le même prétraitement est appliqué à l'entraînement, au test et aux nouvelles données. |
| Données versionnées | instantanés (lot 1) | On sait toujours avec quelles données un résultat a été produit, sans fuite du futur. |
| Seuils dans un fichier | `config/settings.yaml` | Changer un seuil ne demande pas de modifier le code. |
| Le backend ne calcule pas | `mlclient/MlServiceClient.java` | Un seul endroit parle à ml-service ; ses erreurs sont relayées avec leur message. |

## Le code de chaque service

```
ml-service/src/epiveille_ml/
├── api/            routes FastAPI (routers/) et schémas JSON (schemas/)
├── core/           registre, configuration, erreurs, date, interfaces communes
├── data/           sources (connectors/), jeux construits (epidemic/), démo, lecture
├── db/             modèles SQLAlchemy (models/) et requêtes (repositories/)
├── exploration/    statistiques et profils des jeux de données
├── preprocessing/  recette et étapes (steps/)
├── ml/             supervised/, forecasting/, clustering/, rules/, anomalies/
├── explain/        importance, SHAP, ALE, contrefactuels, modèle de substitution
├── lifecycle/      MLflow, surveillance, dérive, règles de réentraînement, promotion
├── flows/          flows Prefect, déclarés dans serve.py
├── storage/        fichiers produits (jeux, modèles, rapports)
└── pyexec/         client du sandbox

backend/src/main/java/fr/epiveille/
├── config/         sécurité (rôles, jetons)
├── security/       connexion, jetons JWT
├── user/           comptes et comptes de test
├── mlclient/       client de ml-service et ses records
├── training/, algorithm/, analysis/, dataset/, …   une route par domaine
├── agent/          assistant : LLM et outils
├── query/          questions en langage naturel et contrôle du SQL
└── events/         événements reçus de ml-service

frontend/src/
├── api/            appels au backend et types (generated/ : types générés)
├── auth/           connexion
├── components/     éléments réutilisables (tableaux, formulaires, mise en page)
├── features/       une page par dossier
└── hooks/          useApi
```


## agent-service : la logique des agents (10e service)

**Pourquoi un service à part, en Python ?**

- LangGraph et LangChain sont des bibliothèques Python, comme tout notre ML.
- ml-service reste un service de **calcul** : il ne sait pas qui est connecté et n'attend pas un
  LLM qui met plusieurs secondes à répondre.
- Spring Boot reste la **porte d'entrée** : JWT, rôles, historique des conversations, alertes.

**Chemin d'une question**

```mermaid
sequenceDiagram
    participant N as Navigateur (React)
    participant B as backend (Spring Boot)
    participant A as agent-service (LangGraph)
    participant M as ml-service (FastAPI)
    participant S as sandbox
    N->>B: question + JWT
    B->>B: vérifie le JWT et le rôle, enregistre la question
    B->>A: POST /chat (question, rôle) + X-Internal-Token
    A->>M: outils = routes de ml-service
    A->>S: code Python écrit par un agent (si besoin)
    A-->>B: réponse + étapes suivies
    B->>B: enregistre la réponse
    B-->>N: réponse affichée
```

**Règles**

| Règle | Pourquoi |
|---|---|
| Seul le backend appelle agent-service (en-tête `X-Internal-Token`) | Le contrôle d'accès reste à un seul endroit |
| Le rôle de l'utilisateur accompagne chaque question | Un USER ne peut pas faire faire à l'agent une action d'ADMIN |
| Les agents ne calculent rien : leurs outils appellent les routes de ml-service | Mêmes calculs que l'atelier, testés une seule fois |
| Le code écrit par un agent s'exécute uniquement dans le sandbox | Pas d'accès à Internet ni aux fichiers |
| Requêtes SQL des agents : compte en lecture seule | Un agent ne peut rien modifier dans la base |
| Clés des LLM (Groq, Gemini…) uniquement dans `.env` | Jamais dans Git |

agent-service est sur le réseau `internal` uniquement ; son port 8100 n'est ouvert que sur la
machine locale (`127.0.0.1`), pour les tests.

**Les 8 agents prévus** (tâches T13 à T19) : Orchestrateur, Données, Analyste, MLOps, Veille,
Juge, Alerte et bulletin, Vérificateur. Boucle d'amélioration : Veille → Juge → l'expert valide
→ MLOps réentraîne → l'admin met en service.
