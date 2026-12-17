"""Routes de l'API (api/main.py)."""

from epiveille_agents.api import main
from epiveille_agents.graph import build_graph
from epiveille_agents.tools import build_tools
from tests.conftest import TOKEN
from tests.fakes import client_ml, llm_qui_appelle_lister_algorithmes

QUESTION = {
    "conversationId": "c1",
    "question": "Quels algorithmes de classification ?",
    "role": "USER",
}


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_chat_refuse_sans_jeton(client):
    assert client.post("/chat", json=QUESTION).status_code == 401


def test_chat_repond_en_appelant_une_route(client, monkeypatch):
    llm = llm_qui_appelle_lister_algorithmes("La forêt aléatoire est disponible.")
    graph = build_graph(llm, build_tools(client_ml()))
    monkeypatch.setattr(main, "get_graph", lambda: graph)

    response = client.post("/chat", json=QUESTION, headers={"X-Internal-Token": TOKEN})

    assert response.status_code == 200
    assert response.json() == {
        "conversationId": "c1",
        "answer": "La forêt aléatoire est disponible.",
        "steps": [{"tool": "lister_algorithmes", "arguments": {"famille": "classification"}}],
    }
