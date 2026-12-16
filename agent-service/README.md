# agent-service

Squelette du service des agents d'EpiVeille (Python, **LangGraph**). La logique est à coder
dans T13 puis T14 à T19 : les fonctions non codées renvoient 501 avec « Pas encore codé ».

- Appelé **uniquement par le backend** (en-tête `X-Internal-Token`) : le backend vérifie le JWT
  et le rôle, garde l'historique, puis transmet la question ici.
- Les agents **ne calculent rien** : leurs outils appellent les routes de ml-service.

| Fichier | Rôle |
|---|---|
| `api/main.py` | routes `GET /health` et `POST /chat` (501 pour l'instant) |
| `graph.py` | le graphe LangGraph (à coder) |
| `tools.py` | les outils, une fonction par route de ml-service (à coder) |
| `llm.py` | choix du modèle de langage (à coder) |
| `config.py` | variables d'environnement |

## Lancer

    docker compose up -d --build agent-service
    docker compose exec agent-service pytest -q

Documentation interactive : http://localhost:8100/docs
