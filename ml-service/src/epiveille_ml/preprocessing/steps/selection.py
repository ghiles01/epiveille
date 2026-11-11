"""Sélection de variables. (Lot 2)"""

from __future__ import annotations

from typing import Any

from epiveille_ml.core.errors import NotImplementedYet
from epiveille_ml.core.registry import Param, register


@register(
    "preprocessing",
    "variance_threshold",
    "Retirer les variables presque constantes",
    description="Supprime les colonnes qui varient trop peu.",
    params=(Param("threshold", "float", 0.0, "Variance minimale", min=0.0),),
)
def variance_threshold(**params: Any) -> Any:
    raise NotImplementedYet("Retirer les variables presque constantes", "lot 2")


@register(
    "preprocessing",
    "correlation_filter",
    "Retirer les variables trop corrélées",
    description="Garde une seule colonne par groupe très corrélé.",
    params=(Param("threshold", "float", 0.95, "Corrélation maximale", min=0.5, max=1.0),),
)
def correlation_filter(**params: Any) -> Any:
    raise NotImplementedYet("Retirer les variables trop corrélées", "lot 2")


@register(
    "preprocessing",
    "model_importance",
    "Garder les variables importantes",
    description="Garde les variables les plus utiles à un modèle.",
    params=(Param("top_k", "int", 20, "Nombre de variables", min=1),),
)
def model_importance(**params: Any) -> Any:
    raise NotImplementedYet("Garder les variables importantes", "lot 2")
