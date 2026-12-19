"""Le graphe (graph.py) : faux LLM et faux ml-service, sans réseau."""

from langchain_core.messages import AIMessage

from epiveille_agents.graph import build_graph
from epiveille_agents.tools import build_tools
from tests.fakes import FakeLLM, client_ml, llm_qui_appelle_lister_algorithmes

CONFIG = {"configurable": {"thread_id": "c1"}}


def test_l_agent_appelle_l_outil_puis_repond():
    llm = llm_qui_appelle_lister_algorithmes("La forêt aléatoire est disponible.")
    graph = build_graph(llm, build_tools(client_ml()))

    out = graph.invoke({"messages": [("user", "Quels algorithmes ?")], "role": "USER"}, CONFIG)

    appels = [call["name"] for m in out["messages"] for call in getattr(m, "tool_calls", [])]
    assert appels == ["lister_algorithmes"]
    assert "Forêt aléatoire" in out["messages"][-2].content  # résultat de l'outil
    assert out["messages"][-1].content == "La forêt aléatoire est disponible."


def test_sans_outil_l_agent_repond_directement():
    llm = FakeLLM(messages=iter([AIMessage(content="Bonjour !")]))
    graph = build_graph(llm, build_tools(client_ml()))

    out = graph.invoke({"messages": [("user", "Bonjour")], "role": "USER"}, CONFIG)

    assert out["messages"][-1].content == "Bonjour !"


def test_la_memoire_garde_la_conversation():
    llm = FakeLLM(messages=iter([AIMessage(content="Réponse 1"), AIMessage(content="Réponse 2")]))
    graph = build_graph(llm, build_tools(client_ml()))

    graph.invoke({"messages": [("user", "Question 1")], "role": "USER"}, CONFIG)
    out = graph.invoke({"messages": [("user", "Question 2")], "role": "USER"}, CONFIG)

    contenus = [m.content for m in out["messages"]]
    assert contenus == ["Question 1", "Réponse 1", "Question 2", "Réponse 2"]
