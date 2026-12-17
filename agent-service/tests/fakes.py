"""Faux LLM et faux ml-service : les tests tournent sans réseau ni clé."""

import httpx
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage


class FakeLLM(GenericFakeChatModel):
    """Renvoie, dans l'ordre, les réponses préparées. bind_tools ne change rien."""

    def bind_tools(self, tools, **kwargs):
        return self


def llm_qui_appelle_lister_algorithmes(reponse_finale: str) -> FakeLLM:
    """1re réponse : « appelle lister_algorithmes(classification) » ; 2e : le texte final."""
    return FakeLLM(
        messages=iter(
            [
                AIMessage(
                    content="",
                    tool_calls=[
                        {
                            "name": "lister_algorithmes",
                            "args": {"famille": "classification"},
                            "id": "appel-1",
                        }
                    ],
                ),
                AIMessage(content=reponse_finale),
            ]
        )
    )


def faux_ml_algorithmes(request: httpx.Request) -> httpx.Response:
    """Faux ml-service : GET /algorithms renvoie la forêt aléatoire."""
    assert request.url.path == "/algorithms"
    return httpx.Response(200, json=[{"key": "random_forest", "label": "Forêt aléatoire"}])


def client_ml(reponse=faux_ml_algorithmes) -> httpx.Client:
    return httpx.Client(base_url="http://ml-service", transport=httpx.MockTransport(reponse))
