"""Modèle principal : gradient boosting par quantiles (LightGBM). (Lot 3)"""

from __future__ import annotations

from typing import Any

from epiveille_ml.core.errors import NotImplementedYet
from epiveille_ml.core.registry import Param, register


@register(
    "forecasting",
    "lightgbm_quantile",
    "LightGBM par quantiles",
    description="Prévision à 1 et 2 semaines, avec intervalle.",
    params=(
        Param("quantiles", "str", "0.1,0.5,0.9", "Quantiles"),
        Param("n_estimators", "int", 500, "Nombre d'arbres", min=50, max=5000),
        Param("learning_rate", "float", 0.05, "Taux d'apprentissage", min=0.001, max=1.0),
    ),
)
def lightgbm_quantile(**params: Any) -> Any:
    raise NotImplementedYet("LightGBM par quantiles", "lot 3")
