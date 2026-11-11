"""Table de prévision : une ligne par région, semaine et classe d'âge. (Lot 1)"""

from __future__ import annotations

from typing import TYPE_CHECKING

from epiveille_ml.core.errors import NotImplementedYet

if TYPE_CHECKING:
    import pandas as pd


from datetime import date


def build_forecast_table(observations: pd.DataFrame, as_of: date) -> pd.DataFrame:
    """Valeurs passées, calendrier, tendances, et cibles à 1 et 2 semaines.

    N'utilise que les données connues à la date as_of (pas de fuite du futur).
    """
    raise NotImplementedYet("Table de prévision", "lot 1")
