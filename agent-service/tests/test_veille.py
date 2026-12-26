"""Agent Veille (agents/veille.py), son outil et sa route : faux LLM et faux ml-service. (T18)"""

import httpx
from langchain_core.messages import AIMessage

from epiveille_agents.agents.veille import CONSIGNES_VEILLE, OUTILS, build_veille_graph, demande
from epiveille_agents.api import main
from epiveille_agents.tools import build_tools
from tests.conftest import TOKEN
from tests.fakes import FakeLLM

SIGNAL = {
    "firstSeen": "2026-12-21",
    "publishedOn": "2026-12-21",
    "source": "spf_communiques",
    "kind": "actualite",
    "title": "Grippe saisonnière : entrée en phase épidémique",
    "summary": "",
    "url": "https://www.santepubliquefrance.fr/grippe",
    "regionCode": None,
    "probability": 0.98,
    "relevant": True,
    "classifier": "bilstm:run-1",
}
RESUME = "Cette semaine, Santé publique France annonce l'entrée en phase épidémique (21/12)."


def faux_ml(requetes: list):
    def reponse(request: httpx.Request) -> httpx.Response:
        requetes.append(request)
        assert request.url.path == "/signals"
        return httpx.Response(200, json=[SIGNAL])

    return httpx.Client(base_url="http://ml-service", transport=httpx.MockTransport(reponse))


def llm_qui_lit_les_signaux(args: dict) -> FakeLLM:
    return FakeLLM(
        messages=iter(
            [
                AIMessage(
                    content="",
                    tool_calls=[{"name": "lister_signaux_veille", "args": args, "id": "v-1"}],
                ),
                AIMessage(content=RESUME),
            ]
        )
    )


def outil_signaux(ml):
    return next(t for t in build_tools(ml) if t.name == "lister_signaux_veille")


def test_outil_par_defaut_les_pertinents_des_7_derniers_jours():
    requetes = []
    resultat = outil_signaux(faux_ml(requetes)).invoke({})

    assert resultat == [SIGNAL]
    params = requetes[0].url.params
    assert params["days"] == "7"
    assert params["relevantOnly"] == "true"
    assert "region" not in params


def test_outil_transmet_region_periode_et_tous():
    requetes = []
    outil_signaux(faux_ml(requetes)).invoke({"region": "53", "jours": 14, "tous": True})

    params = requetes[0].url.params
    assert (params["region"], params["days"], params["relevantOnly"]) == ("53", "14", "false")


def test_l_agent_veille_n_a_que_ses_outils():
    ml = faux_ml([])
    graph = build_veille_graph(llm_qui_lit_les_signaux({}), build_tools(ml))
    assert set(graph.get_graph().nodes["tools"].data.tools_by_name) == set(OUTILS)
    assert "Juge" in CONSIGNES_VEILLE  # il ne décide pas de l'entrée dans le modèle


def test_l_agent_veille_lit_les_signaux_puis_resume():
    requetes = []
    graph = build_veille_graph(
        llm_qui_lit_les_signaux({"jours": 7}), build_tools(faux_ml(requetes))
    )

    out = graph.invoke(
        {"messages": [("user", demande(None, 7))], "role": "USER"},
        {"configurable": {"thread_id": "v1"}},
    )

    assert len(requetes) == 1
    assert "phase épidémique" in out["messages"][-2].content  # résultat de l'outil
    assert out["messages"][-1].content == RESUME


def test_demande_cite_la_region_et_la_periode():
    assert "région de code 53" in demande("53", 14)
    assert "14 derniers jours" in demande("53", 14)
    assert "la France" in demande(None, 7)


def test_route_veille_resume(client, monkeypatch):
    graph = build_veille_graph(llm_qui_lit_les_signaux({"region": "53"}), build_tools(faux_ml([])))
    monkeypatch.setattr(main, "get_veille_graph", lambda: graph)

    response = client.post(
        "/veille/resume", json={"region": "53", "days": 7}, headers={"X-Internal-Token": TOKEN}
    )

    assert response.status_code == 200
    assert response.json() == {
        "answer": RESUME,
        "steps": [{"tool": "lister_signaux_veille", "arguments": {"region": "53"}}],
    }


def test_route_veille_resume_protegee_et_validee(client):
    assert client.post("/veille/resume", json={}).status_code == 401
    mauvaise = client.post(
        "/veille/resume", json={"region": "Bretagne"}, headers={"X-Internal-Token": TOKEN}
    )
    assert mauvaise.status_code == 422
