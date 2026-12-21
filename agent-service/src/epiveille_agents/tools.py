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

    @tool
    def lister_signaux_veille(region: str | None = None, jours: int = 7, tous: bool = False) -> Any:
        """Liste les signaux de veille (actualités de Santé publique France, presse santé,
        vagues de froid) collectés et classés chaque lundi. Par défaut : les signaux jugés
        pertinents pour la grippe pendant les 7 derniers jours. region, facultative : code
        INSEE de la région (par exemple 53 pour la Bretagne), renvoie aussi les signaux
        nationaux. jours : taille de la période (1 à 365). tous : true pour inclure aussi les
        signaux jugés non pertinents. Chaque signal a un titre, une source, une date, une
        adresse et une probabilité d'être pertinent."""
        params: dict[str, Any] = {"days": jours, "relevantOnly": not tous}
        if region:
            params["region"] = region
        return appeler(ml, "GET", "/signals", params=params)

    return [lister_algorithmes, lister_signaux_veille]
