"""Outils des agents : chaque outil appelle une route de ml-service. (T13)"""

from typing import Any

import httpx
from langchain_core.tools import tool


def appeler(ml: httpx.Client, method: str, path: str, **kwargs: Any) -> Any:
    """Appelle ml-service ; une erreur devient un message lisible par le LLM."""
    try:
        response = ml.request(method, path, **kwargs)
    except httpx.HTTPError:
        return {"erreur": "Le service de calcul ne répond pas."}
    if response.status_code == 501:
        return {"indisponible": response.json().get("detail", "Pas encore codé.")}
    if response.is_error:
        return {"erreur": response.json().get("detail", f"Erreur {response.status_code}")}
    return response.json()


def build_tools(ml: httpx.Client) -> list:
    """Crée les outils, reliés au client HTTP vers ml-service."""

    @tool
    def lister_algorithmes(famille: str | None = None) -> Any:
        """Liste les algorithmes de la plateforme, avec leur description et s'ils sont déjà
        utilisables (implemented). famille, facultative : classification, regression,
        forecasting, clustering, rules, anomalies, preprocessing ou explain."""
        params = {"family": famille} if famille else None
        return appeler(ml, "GET", "/algorithms", params=params)

    return [lister_algorithmes]
