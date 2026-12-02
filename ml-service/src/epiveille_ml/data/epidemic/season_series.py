"""Séries de saisons : les valeurs d'un indicateur, semaine par semaine, saison par saison.

Base commune des profils (season_profiles.py) et des courbes (season_curves.py).
"""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from epiveille_ml.core.errors import DataValidationError
from epiveille_ml.data.epidemic import calendar

if TYPE_CHECKING:
    import pandas as pd

# Sentinelles remonte à 1984 : c'est l'indicateur qui donne le plus de saisons à comparer.
DEFAULT_INDICATOR = "sentinelles_inc100"


def season_series(
    observations: pd.DataFrame,
    as_of: date,
    indicator: str = DEFAULT_INDICATOR,
    age_group: str = "tous",
) -> pd.DataFrame:
    """Les semaines de saison (40 à 15) connues à as_of.

    Colonnes : region_code, season, week, week_of_season, value.
    """
    obs = observations[
        (observations["indicator"] == indicator)
        & (observations["age_group"] == age_group)
        & (observations["week"] <= calendar.week_of(as_of))
    ]
    if obs.empty:
        raise DataValidationError(
            f"Aucune observation « {indicator} » ({age_group}) connue au {as_of}."
        )
    obs = obs[obs["week"].map(calendar.in_season)]
    series = obs[["region_code", "week", "value"]].copy()
    series["season"] = series["week"].map(calendar.season)
    series["week_of_season"] = series["week"].map(calendar.week_of_season)
    return series.sort_values(["region_code", "season", "week_of_season"]).reset_index(drop=True)[
        ["region_code", "season", "week", "week_of_season", "value"]
    ]


def season_length(season: str) -> int:
    """Nombre de semaines de la saison : 28, ou 29 si l'année de départ compte 53 semaines."""
    start = int(season[:4])
    return calendar.week_of_season(f"{start + 1}-S{calendar.SEASON_END_WEEK:02d}")


def is_complete(season: str, as_of: date) -> bool:
    """Vrai si la saison est terminée à la date as_of (semaine 15 passée)."""
    end = f"{int(season[5:])}-S{calendar.SEASON_END_WEEK:02d}"
    return calendar.week_of(as_of) > end
