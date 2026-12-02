"""Courbes de saisons : la courbe hebdomadaire complète, normalisée. (Lot 1)

Une ligne par région et saison ; colonnes w01 à w29 : la valeur de chaque semaine de la saison
(w01 = semaine 40), divisée par le pic de la saison. Ainsi deux saisons de même forme mais
d'intensités différentes ont des courbes proches. w29 n'existe que si l'année de départ compte
53 semaines ; sinon elle est vide.

Sert au clustering de séries (DTW) et à la recherche de saisons semblables (lot 4).
"""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from epiveille_ml.data.epidemic import calendar
from epiveille_ml.data.epidemic.season_series import (
    DEFAULT_INDICATOR,
    is_complete,
    season_series,
)

if TYPE_CHECKING:
    import pandas as pd

MAX_WEEKS = 29
WEEK_COLUMNS = [f"w{i:02d}" for i in range(1, MAX_WEEKS + 1)]


def build_season_curves(
    observations: pd.DataFrame, as_of: date, indicator: str = DEFAULT_INDICATOR
) -> pd.DataFrame:
    """Colonnes : region_code, season, complete, atypical, peak_value, w01 … w29."""
    series = season_series(observations, as_of, indicator)
    curves = series.pivot_table(
        index=["region_code", "season"], columns="week_of_season", values="value", aggfunc="last"
    )
    curves.columns = [f"w{int(week):02d}" for week in curves.columns]
    curves = curves.reindex(columns=WEEK_COLUMNS)
    peak = curves.max(axis=1)
    curves = curves.div(peak.where(peak > 0), axis=0)
    curves = curves.reset_index()
    curves.insert(2, "complete", curves["season"].map(lambda season: is_complete(season, as_of)))
    curves.insert(3, "atypical", curves["season"].isin(calendar.ATYPICAL_SEASONS))
    curves.insert(4, "peak_value", peak.to_numpy())
    return curves
