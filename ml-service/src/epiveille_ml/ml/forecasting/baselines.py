"""Méthodes de référence : le modèle principal doit faire mieux qu'elles. (T2)"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from epiveille_ml.core.registry import Param, register
from epiveille_ml.data.epidemic import calendar
from epiveille_ml.data.epidemic.forecast_table import TARGET
from epiveille_ml.ml.forecasting.base import ResidualIntervalForecaster

if TYPE_CHECKING:
    import pandas as pd


class Persistence(ResidualIntervalForecaster):
    """La semaine prochaine sera comme cette semaine."""

    def _point(self, rows, observations, horizon: int):
        return rows[TARGET].to_numpy(float)


class SeasonalMean(ResidualIntervalForecaster):
    """Moyenne de la même semaine pendant les saisons passées.

    Pour la semaine visée (t + horizon), on prend la valeur de la même semaine de l'année,
    même région et même classe d'âge, sur les « seasons » années précédentes. S'il n'y en a
    aucune, on reprend la valeur actuelle (persistance).
    """

    def __init__(self, seasons: int = 5) -> None:
        self.seasons = seasons

    def _point(self, rows: pd.DataFrame, observations: pd.DataFrame, horizon: int):
        import numpy as np

        past = observations[observations["indicator"] == TARGET][
            ["region_code", "age_group", "week", "value"]
        ].copy()
        past["year"] = past["week"].str[:4].astype(int)
        past["number"] = past["week"].str[-2:].astype(int)

        wanted = rows[["region_code", "age_group", "week"]].copy()
        wanted["_row"] = np.arange(len(wanted))
        target_week = wanted["week"].map(lambda week: calendar.shift(week, horizon))
        wanted["target_year"] = target_week.str[:4].astype(int)
        wanted["number"] = target_week.str[-2:].astype(int)

        merged = wanted.merge(past, on=["region_code", "age_group", "number"])
        age = merged["target_year"] - merged["year"]
        merged = merged[(age >= 1) & (age <= self.seasons)]
        means = merged.groupby("_row")["value"].mean()

        point = means.reindex(range(len(wanted))).to_numpy(float)
        current = rows[TARGET].to_numpy(float)
        return np.where(np.isnan(point), current, point)


@register(
    "forecasting",
    "persistence",
    "Persistance",
    description="La semaine prochaine sera comme cette semaine.",
    implemented=True,
)
def persistence(**params: Any) -> Persistence:
    return Persistence()


@register(
    "forecasting",
    "seasonal_mean",
    "Référence saisonnière",
    description="Moyenne des mêmes semaines des saisons passées.",
    params=(Param("seasons", "int", 5, "Nombre de saisons", min=1, max=30),),
    implemented=True,
)
def seasonal_mean(seasons: int = 5, **params: Any) -> SeasonalMean:
    return SeasonalMean(seasons=seasons)
