# 13. Ajouter un agent ou un outil (agent-service)

Les agents d'EpiVeille sont dans `agent-service/`, en Python, avec **LangGraph**.
Ce guide explique comment ajouter un **outil** (ce qu'un agent sait faire) puis un **agent**.

## Les mots à connaître

| Mot | Ce que c'est |
|---|---|
| LLM | Modèle de langage (Llama via Groq, Gemini…) : il lit la question et décide quoi faire |
| Outil | Une fonction Python que le LLM peut appeler ; chez nous, elle appelle une route de ml-service |
| Agent | Un LLM + des consignes + ses outils |
| Graphe (LangGraph) | Le schéma qui relie les agents : qui parle après qui |
| État | Ce que le graphe garde pendant une question (messages, rôle de l'utilisateur…) |

## Avant de commencer

1. Prends l'issue et crée la branche, comme d'habitude :
   `git switch main`, `git pull`, `git switch -c lot6/<sujet>`.
2. Vérifie que le service tourne : `docker compose ps agent-service` → **healthy**.
3. Ouvre http://localhost:8100/docs pour voir les routes.

## Ajouter un outil

Un outil = une route de ml-service que le LLM peut appeler. Tout est expliqué dans le
**guide 08 · Ajouter un outil à l'agent** (forme d'un outil, garde-fous, tests).

## Ajouter un agent

1. Crée `agent-service/src/epiveille_agents/agents/<nom>.py` avec :
   - ses **consignes** (texte en français : rôle, ce qu'il doit faire, « n'invente jamais un
     chiffre ») ;
   - la **liste de ses outils** (seulement ceux dont il a besoin) ;
   - une fonction qui crée son nœud pour le graphe.
2. Branche-le dans `graph.py` : ajoute le nœud et la flèche depuis l'orchestrateur.
3. Respecte le **rôle** de l'utilisateur, présent dans l'état : une action réservée à l'ADMIN
   (mettre un modèle en service…) est refusée pour un USER.
4. Écris un test avec un **faux LLM** qui renvoie des réponses préparées : le test vérifie que
   l'agent appelle le bon outil et renvoie la bonne réponse, sans réseau.

## Règles

- Un agent **ne calcule rien** lui-même : il appelle les routes de ml-service.
- Le code Python qu'un agent écrit s'exécute **dans le sandbox**, jamais dans agent-service.
- Requêtes SQL : uniquement via le compte en **lecture seule**.
- Les clés des LLM restent dans `.env`.
- Les tests n'appellent **jamais** un vrai LLM.

## Vérifier avant la PR

    docker compose exec agent-service pytest -q
    docker compose exec agent-service ruff check .
    docker compose exec agent-service ruff format .

Puis essaie la vraie question sur http://localhost:8100/docs (route `POST /chat`, avec ton
`INTERNAL_API_TOKEN` dans le champ `x-internal-token`).
