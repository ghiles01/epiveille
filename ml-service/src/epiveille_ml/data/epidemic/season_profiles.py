"""Profils de saisons : une ligne par région et saison. (Lot 1)

Résume chaque saison en quelques chiffres comparables, pour le clustering (lot 4).

Définitions (sans seuil épidémique absolu, qui varie selon les régions et les années) :
    - pic : la semaine où l'indicateur est le plus haut ;
    - période épidémique : les semaines où l'indicateur dépasse la moitié du pic
      (« largeur à mi-hauteur ») ; début et fin sont la première et la dernière de ces semaines ;
    - montée et descente : nombre de semaines entre le début et le pic, puis entre le pic et la fin.
"""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from epiveille_ml.core.errors import DataValidationError
from epiveille_ml.data.epidemic import calendar
from epiveille_ml.data.epidemic.season_series import (
    DEFAULT_INDICATOR,
    is_complete,
    season_series,
)

if TYPE_CHECKING:
    import pandas as pd

HALF = 0.5
# Une saison avec moins de semaines observées que cela est jugée trop incomplète.
MIN_WEEKS = 20
# Rapports par âge : indicateur des urgences, connu par classe d'âge (Odissé).
AGE_INDICATOR = "urgences_taux"

COLUMNS = [
    "region_code",
    "season",
    "complete",
    "atypical",
    "weeks_observed",
    "peak_value",
    "peak_week",
    "start_week",
    "end_week",
    "duration_weeks",
    "rise_weeks",
    "fall_weeks",
    "total",
    "ratio_0_4",
    "ratio_65_plus",
]


def build_season_profiles(
    observations: pd.DataFrame, as_of: date, indicator: str = DEFAULT_INDICATOR
) -> pd.DataFrame:
    """Les profils de toutes les saisons connues à as_of.

    Les semaines (peak_week, start_week, end_week) sont des positions dans la saison :
    1 = semaine 40. La saison en cours a complete = False : ses chiffres vont encore bouger.
    """
    import pandas as pd

    series = season_series(observations, as_of, indicator)
    rows = []
    for (region, season), group in series.groupby(["region_code", "season"], sort=True):
        rows.append(_profile(region, season, group, as_of))
    profiles = pd.DataFrame(rows)
    ratios = _age_ratios(observations, as_of)
    profiles = profiles.merge(ratios, on=["region_code", "season"], how="left")
    for column in ("ratio_0_4", "ratio_65_plus"):
        if column not in profiles:
            profiles[column] = float("nan")
    return profiles[COLUMNS]


def _profile(region: str, season: str, group: pd.DataFrame, as_of: date) -> dict:
    values = group.set_index("week_of_season")["value"]
    peak_week = int(values.idxmax())
    peak_value = float(values.max())
    above = values[values >= HALF * peak_value].index if peak_value > 0 else []
    start = int(min(above)) if len(above) else None
    end = int(max(above)) if len(above) else None
    return {
        "region_code": region,
        "season": season,
        "complete": is_complete(season, as_of) and len(values) >= MIN_WEEKS,
        "atypical": season in calendar.ATYPICAL_SEASONS,
        "weeks_observed": len(values),
        "peak_value": peak_value,
        "peak_week": peak_week,
        "start_week": start,
        "end_week": end,
        "duration_weeks": (end - start + 1) if start is not None else 0,
        "rise_weeks": (peak_week - start) if start is not None else None,
        "fall_weeks": (end - peak_week) if end is not None else None,
        "total": float(values.sum()),
    }


def _age_ratios(observations: pd.DataFrame, as_of: date) -> pd.DataFrame:
    """Moyenne de saison des urgences chez les 0-4 ans et les 65 ans et plus, rapportée à tous âges.

    Un rapport de 2 veut dire : deux fois plus de passages pour grippe que dans la population
    générale. Vide si Odissé ne couvre pas la saison.
    """
    import pandas as pd

    means = {}
    for age_group in ("tous", "0-4", "65+"):
        try:
            series = season_series(observations, as_of, AGE_INDICATOR, age_group)
        except DataValidationError:  # indicateur absent : pas de rapport
            return pd.DataFrame(columns=["region_code", "season", "ratio_0_4", "ratio_65_plus"])
        means[age_group] = series.groupby(["region_code", "season"])["value"].mean()
    table = pd.DataFrame(means)
    base = table["tous"].where(table["tous"] > 0)
    table["ratio_0_4"] = table["0-4"] / base
    table["ratio_65_plus"] = table["65+"] / base
    return table[["ratio_0_4", "ratio_65_plus"]].reset_index()
