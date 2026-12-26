"""Point d'entrée de l'API d'agent-service.

Seul le backend l'appelle (jeton interne) : il a déjà vérifié le JWT et le rôle,
et il garde l'historique des conversations.
"""

import uuid
from functools import lru_cache
from typing import Annotated, Literal

import httpx
from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse
from langchain_core.messages import HumanMessage
from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

from epiveille_agents import __version__
from epiveille_agents.agents.veille import build_veille_graph, demande
from epiveille_agents.config import Settings, get_settings
from epiveille_agents.errors import NotImplementedYet
from epiveille_agents.graph import build_graph
from epiveille_agents.llm import build_llm
from epiveille_agents.tools import build_tools

SettingsDep = Annotated[Settings, Depends(get_settings)]

app = FastAPI(
    title="EpiVeille agent-service",
    version=__version__,
    description="Logique des agents (LangGraph). Appelé uniquement par le backend.",
)


@app.exception_handler(NotImplementedYet)
async def not_implemented(request: Request, error: NotImplementedYet) -> JSONResponse:
    return JSONResponse(status_code=501, content={"detail": str(error)})


class ApiModel(BaseModel):
    """JSON en camelCase, comme le reste du projet."""

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


class ChatIn(ApiModel):
    conversation_id: str
    question: str = Field(min_length=1, max_length=4000)
    role: Literal["USER", "EXPERT", "ADMIN"] = "USER"


class Step(ApiModel):
    tool: str
    arguments: dict


class ChatOut(ApiModel):
    conversation_id: str
    answer: str
    steps: list[Step]


def check_internal_token(
    settings: SettingsDep,
    x_internal_token: Annotated[str | None, Header()] = None,
) -> None:
    """Refuse toute requête qui ne vient pas du backend."""
    if not settings.internal_api_token or x_internal_token != settings.internal_api_token:
        raise HTTPException(status_code=401, detail="Jeton interne absent ou invalide.")


class VeilleIn(ApiModel):
    region: str | None = Field(default=None, pattern=r"^\d{2}$")
    days: int = Field(default=7, ge=1, le=365)


class VeilleOut(ApiModel):
    answer: str
    steps: list[Step]


@lru_cache
def get_tools() -> list:
    settings = get_settings()
    ml = httpx.Client(base_url=settings.ml_service_url, timeout=settings.http_timeout)
    return build_tools(ml)


@lru_cache
def get_graph():
    """Le graphe des agents, construit une seule fois : sa mémoire dure tant que le service tourne."""
    return build_graph(build_llm(get_settings()), get_tools())


@lru_cache
def get_veille_graph():
    """Le graphe de l'agent Veille (T18)."""
    return build_veille_graph(build_llm(get_settings()), get_tools())


def steps_of(messages) -> list[Step]:
    """Les outils appelés depuis la dernière question (la mémoire contient aussi les précédentes)."""
    start = max(i for i, message in enumerate(messages) if isinstance(message, HumanMessage))
    return [
        Step(tool=call["name"], arguments=call["args"])
        for message in messages[start:]
        for call in getattr(message, "tool_calls", [])
    ]


@app.get("/health", tags=["santé"])
def health() -> dict[str, str]:
    """Indique que le service répond."""
    return {"status": "ok"}


@app.post(
    "/chat",
    response_model=ChatOut,
    response_model_by_alias=True,
    dependencies=[Depends(check_internal_token)],
    tags=["agents"],
)
def chat(body: ChatIn, settings: SettingsDep) -> ChatOut:
    """Répond à une question en langage naturel, en appelant les outils nécessaires."""
    result = get_graph().invoke(
        {"messages": [HumanMessage(body.question)], "role": body.role},
        config={
            # Même conversationId = même conversation : le graphe retrouve les messages passés.
            "configurable": {"thread_id": body.conversation_id},
            # Garde-fou : pas plus de max_steps allers-retours agent -> outil.
            "recursion_limit": 2 * settings.max_steps + 1,
        },
    )
    messages = result["messages"]
    return ChatOut(
        conversation_id=body.conversation_id,
        answer=messages[-1].content,
        steps=steps_of(messages),
    )


@app.post(
    "/veille/resume",
    response_model=VeilleOut,
    response_model_by_alias=True,
    dependencies=[Depends(check_internal_token)],
    tags=["agents"],
)
def veille_summary(body: VeilleIn, settings: SettingsDep) -> VeilleOut:
    """L'agent Veille (T18) résume les signaux pertinents de la période, pour une région ou
    pour toute la France. Chaque appel est indépendant (pas de mémoire de conversation)."""
    result = get_veille_graph().invoke(
        {"messages": [HumanMessage(demande(body.region, body.days))], "role": "USER"},
        config={
            "configurable": {"thread_id": f"veille-{uuid.uuid4()}"},
            "recursion_limit": 2 * settings.max_steps + 1,
        },
    )
    messages = result["messages"]
    return VeilleOut(answer=messages[-1].content, steps=steps_of(messages))
