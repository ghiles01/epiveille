"""Le graphe LangGraph des agents. (T13, puis T14 à T19)

À coder : build_graph(llm, tools) assemble un StateGraph
    agent --(veut un outil)--> outils --> agent --(a fini)--> fin
Les tâches suivantes ajoutent l'orchestrateur et les agents spécialisés.
"""

"""Le graphe LangGraph des agents. (T13)"""

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

CONSIGNES = (
    "Tu es l'assistant d'EpiVeille, pour des médecins. Réponds en français, simplement. "
    "N'invente jamais un chiffre : chaque chiffre vient d'un outil. Si un outil répond "
    "« indisponible », dis-le honnêtement."
)


class State(MessagesState):
    role: str


def build_graph(llm, tools, checkpointer=None, consignes: str = CONSIGNES):
    """agent --(veut un outil)--> outils --> agent --(a fini)--> fin

    consignes : le rôle de l'agent ; par défaut l'assistant général. Un agent spécialisé
    (agents/veille.py…) passe les siennes, avec seulement ses outils.
    """
    llm_with_tools = llm.bind_tools(tools)

    def agent(state: State) -> dict:
        messages = [("system", consignes + f" Rôle de l'utilisateur : {state['role']}.")]
        return {"messages": [llm_with_tools.invoke(messages + state["messages"])]}

    graph = StateGraph(State)
    graph.add_node("agent", agent)
    graph.add_node("tools", ToolNode(tools))
    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", tools_condition)  # outil demandé -> tools, sinon fin
    graph.add_edge("tools", "agent")
    return graph.compile(checkpointer=checkpointer or MemorySaver())
