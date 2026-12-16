# 08 · Ajouter un outil à l'agent

L'assistant (lot 5, tâches T13 à T19) répond aux questions en langage naturel. Le modèle de
langage (LLM) ne calcule rien et ne connaît aucun chiffre : il **choisit des outils**,
agent-service les exécute, puis le LLM rédige la réponse à partir de leurs résultats.

```
question -> LLM choisit un outil -> agent-service l'exécute -> résultat -> LLM rédige la réponse
```

Depuis décembre 2026, la logique des agents est dans le **10e service, `agent-service`**, en
Python avec **LangGraph** (et non plus dans le backend Java). Le backend reste la porte
d'entrée : il vérifie le JWT et le rôle, garde l'historique, puis transmet la question.

```
React -> backend (POST /api/chat, JWT) -> agent-service (POST /chat, X-Internal-Token) -> ml-service
```

Le code est dans `agent-service/src/epiveille_agents/` :

| Fichier | Rôle |
|---|---|
| `graph.py` | La boucle LangGraph : le LLM choisit un outil, l'outil s'exécute, le LLM continue ou répond |
| `llm.py` | L'accès au LLM : Groq (en ligne) ou un modèle local, choisi par `LLM_PROVIDER` dans `.env` |
| `tools.py` | Les outils : une fonction par route de ml-service |
| `api/main.py` | La route `POST /chat`, appelée uniquement par le backend |

Côté backend, `backend/src/main/java/fr/epiveille/agent/` ne contient plus que le **relais** :
`ChatController.java` (`POST /api/chat`) et le client qui appelle agent-service avec
l'utilisateur et son rôle.

## La règle

**Un outil appelle une route de ml-service qui existe déjà.** Il ne recalcule rien lui-même et
n'écrit pas de SQL. Ainsi, l'agent donne exactement les mêmes chiffres que les pages de
l'interface. Si la route n'existe pas encore, il faut d'abord la créer dans ml-service (guide
« ajouter une route »).

## La forme d'un outil

Un outil est une fonction Python décorée par `@tool` (bibliothèque `langchain_core`) :

- son **nom** est le nom de la fonction, en snake_case : `obtenir_prevision` ;
- sa **docstring** dit ce que fait l'outil et quand s'en servir : **le LLM choisit à partir de
  ce texte**, il doit donc être clair et précis ;
- ses **paramètres** ont des types Python (`str`, `int`, `str | None`…) : LangChain en fait
  automatiquement le schéma JSON envoyé au LLM ;
- il **renvoie** des données JSON (dictionnaire ou liste), transmises au LLM.

Exemple, dans `tools.py` :

```python
from typing import Any

import httpx
from langchain_core.tools import tool


def build_tools(ml: httpx.Client) -> list:
    """Crée les outils, reliés au client HTTP vers ml-service."""

    @tool
    def obtenir_prevision(region: str) -> Any:
        """Prévision de la grippe à 1 et 2 semaines pour une région, avec son intervalle
        d'incertitude, la semaine des données et la version du modèle.
        region : code INSEE de la région, par exemple 84 (Auvergne-Rhône-Alpes)."""
        return appeler(ml, "GET", "/forecasts", params={"region": region})

    return [obtenir_prevision]
```

`appeler()` est une petite fonction commune de `tools.py` : elle appelle ml-service et
transforme une erreur en message lisible pour le LLM. Une route qui répond **501** (pas encore
codée) donne par exemple `{"indisponible": "Cette fonction n'est pas encore codée…"}`, que le
LLM peut dire honnêtement au médecin au lieu de planter.

Pour qu'un outil soit utilisable, il suffit de l'ajouter à la liste renvoyée par
`build_tools()` : `graph.py` présente cette liste au LLM.

## Les garde-fous

À respecter dans chaque outil et dans les consignes du LLM (`graph.py`) :

- aucun chiffre qui ne vient pas d'un outil ;
- toujours citer la semaine des données et la version du modèle ;
- toujours dire l'incertitude (intervalle de la prévision) ;
- le **rôle** de l'utilisateur (USER, EXPERT, ADMIN) est dans l'état du graphe : un outil qui
  **modifie** quelque chose (`creer_alerte`, `proposer_reentrainement`) vérifie ce rôle et
  prépare une **proposition** qu'un expert valide ; il n'agit jamais seul ;
- les requêtes SQL passent par une route de ml-service et le compte **en lecture seule**,
  jamais par une connexion normale ;
- le code Python écrit par un agent s'exécute dans le `sandbox`, jamais dans agent-service ni
  dans ml-service.

## La clé du LLM

Dans `.env` : `LLM_PROVIDER=groq`, `GROQ_API_KEY=` votre clé (gratuite sur
https://console.groq.com), `GROQ_MODEL=` le modèle. La clé ne va **jamais** dans le code ni sur
GitHub. Sur GitHub, les tests n'appellent jamais le vrai LLM : ils utilisent un faux LLM.

## Tester

L'outil se teste sans LLM et sans ml-service, avec un faux ml-service (`httpx.MockTransport`).
Exemple, dans `agent-service/tests/test_tools.py` :

```python
import httpx

from epiveille_agents.tools import build_tools


def faux_ml_service(request: httpx.Request) -> httpx.Response:
    assert request.url.path == "/forecasts"
    assert request.url.params["region"] == "84"
    return httpx.Response(200, json=[{"region": "84", "week": "2026-S51", "value": 120.5}])


def test_obtenir_prevision_transmet_la_region():
    ml = httpx.Client(base_url="http://ml-service", transport=httpx.MockTransport(faux_ml_service))
    outil = next(t for t in build_tools(ml) if t.name == "obtenir_prevision")

    resultat = outil.invoke({"region": "84"})

    assert resultat[0]["week"] == "2026-S51"
```

La boucle de l'agent se teste avec un **faux LLM** qui renvoie des réponses écrites à l'avance
(« appelle obtenir_prevision avec region=84 », puis le texte final) : le test vérifie que le bon
outil est appelé et que la réponse finale est renvoyée, sans réseau.

Lancer les tests :

    docker compose exec agent-service pytest -q
    docker compose exec agent-service ruff check .

Pour ajouter un **agent** complet (consignes, outils, place dans le graphe), voir le guide 13.
