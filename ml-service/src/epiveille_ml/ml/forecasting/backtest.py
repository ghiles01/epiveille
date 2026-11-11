"""Évaluation « comme dans la vraie vie », semaine après semaine. (Lot 3)"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from epiveille_ml.core.errors import NotImplementedYet

if TYPE_CHECKING:
    import pandas as pd


def backtest(
    forecaster_key: str,
    observations: pd.DataFrame,
    test_season: str,
    horizons: tuple[int, ...] = (1, 2),
) -> dict[str, Any]:
    """Entraîne sur les saisons passées, puis prévoit chaque semaine de test_season
    avec seulement les données connues à cette date. Renvoie MAE, couverture, délai.
    """
    raise NotImplementedYet("Backtest", "lot 3")
