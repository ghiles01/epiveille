# agent-service

Le 10e service d'EpiVeille : la **logique des agents IA**, en Python avec **LangGraph**.

Le médecin pose une question en langage naturel (ou appuie sur « Rapport ») ; les agents
choisissent les bons calculs, les lancent via ml-service et répondent avec des graphiques et des
explications. Le ML reste invisible pour le médecin.

## Où il se place

    Navigateur (React)
        │  question + JWT
        ▼
    backend (Spring Boot)      vérifie le JWT et le rôle, garde l'historique
        │  POST /chat + X-Internal-Token + rôle
        ▼
    agent-service (LangGraph)  comprend la question, choisit les outils
        │                 │
        ▼                 ▼
    ml-service         sandbox
    (calculs)          (code Python écrit par un agent)

- Appelé **uniquement par le backend** : en-tête `X-Internal-Token` (valeur `INTERNAL_API_TOKEN`
  du `.env`).
- Les agents **ne calculent rien** : un outil = une route de ml-service.
- Réseau `internal` seulement ; le port 8100 n'est ouvert que sur ta machine, pour tester.

## Les fichiers

| Fichier | Rôle | État |
|---|---|---|
| `src/epiveille_agents/api/main.py` | routes `GET /health`, `POST /chat` et `POST /veille/resume` (T18) | fait |
| `src/epiveille_agents/graph.py` | le graphe LangGraph (qui parle après qui) | à coder (T13) |
| `src/epiveille_agents/tools.py` | les outils, une fonction par route de ml-service | à coder (T13) |
| `src/epiveille_agents/llm.py` | choix du modèle de langage (Groq gratuit par défaut) | à coder (T13) |
| `src/epiveille_agents/config.py` | variables d'environnement | fait |
| `src/epiveille_agents/errors.py` | `NotImplementedYet` → réponse 501 | fait |
| `src/epiveille_agents/agents/veille.py` | agent Veille : consignes, outil `lister_signaux_veille`, graphe | fait (T18) |
| `tests/` | tests sans vrai LLM ni réseau | fait |

## Les 8 agents prévus

| Tâche | Agent | Rôle |
|---|---|---|
| T13 | socle | graphe, LLM, premiers outils |
| T14 | Orchestrateur, Données, Analyste | répartir, charger les données, analyser et expliquer |
| T15 | MLOps | surveiller et réentraîner les modèles (l'admin valide) |
| T16 | Alerte et bulletin | alertes et bouton « Rapport » |
| T17 | Vérificateur | recalculer chaque chiffre avant affichage |
| T18 | Veille | résumer les signaux extérieurs classés chaque lundi par ml-service (`GET /signals`) |
| T19 | Juge | décider si un signal mérite d'entrer dans le modèle |

## Variables du `.env`

    AGENT_SERVICE_URL=http://agent-service:8100
    LLM_PROVIDER=groq
    GROQ_API_KEY=            # gratuite sur https://console.groq.com
    GROQ_MODEL=llama-3.3-70b-versatile
    INTERNAL_API_TOKEN=...   # le même que pour le backend

Les clés restent dans `.env`, jamais dans Git.

## Commandes

| But | Commande |
|---|---|
| Construire et lancer | `docker compose up -d --build agent-service` |
| Vérifier qu'il tourne | `docker compose ps agent-service` (doit afficher healthy) |
| Lire ses messages | `docker compose logs -f agent-service` |
| Tests | `docker compose exec agent-service pytest -q` |
| Style | `docker compose exec agent-service ruff check .` puis `ruff format .` |
| Essayer les routes | http://localhost:8100/docs |

## Ajouter un outil ou un agent

Voir `docs/guides/13_ajouter_un_agent.md`.
