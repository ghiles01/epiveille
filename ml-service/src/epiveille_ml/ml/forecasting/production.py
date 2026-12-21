"""Prévision « pour de vrai » : celle que le cycle hebdomadaire enregistre. (T4)

Le modèle en service (champion) est fixé ici en attendant le registre MLflow (T9) :
LightGBM par quantiles, le meilleur du backtest de T2 (saison 2024-2025).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from epiveille_ml.core import registry
from epiveille_ml.data.epidemic.forecast_table import HORIZONS

if TYPE_CHECKING:
    import pandas as pd

# T9 remplacera cette constante par le modèle en service dans le registre MLflow.
CHAMPION = "lightgbm_quantile"


def forecast_now(
    observations: pd.DataFrame,
    model_key: str = CHAMPION,
    params: dict[str, Any] | None = None,
    horizon_weeks: int = max(HORIZONS),
) -> pd.DataFrame:
    """Entraîne le modèle sur tout l'historique connu, puis prévoit depuis la dernière semaine.

    Renvoie la sortie de predict() : une ligne par région, classe d'âge et horizon, avec
    les quantiles q10, q50 et q90.
    """
    model = registry.create("forecasting", model_key, **(params or {})).fit(observations)
    return model.predict(horizon_weeks)
