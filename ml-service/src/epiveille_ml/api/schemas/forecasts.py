"""Schémas des prévisions et des semaines observées renvoyées par l'API. (T3)

Les valeurs sont des taux : passages aux urgences pour grippe, pour 100 000 passages avec un
diagnostic codé (indicateur urgences_taux), tous âges confondus.
"""

from typing import Literal

from epiveille_ml.api.schemas.common import ApiModel


class ForecastOut(ApiModel):
    """Une prévision : une région, une semaine prévue, un intervalle à 80 %."""

    region_code: str
    region_name: str
    origin_week: str  # dernière semaine connue au moment de la prévision
    week: str  # semaine prévue (origin_week + horizon_weeks)
    horizon_weeks: int
    value: float  # médiane (q50)
    lower: float  # q10
    upper: float  # q90
    # null tant que ml/forecasting/phase.py n'est pas codé : on n'invente pas de phase.
    phase: Literal["calm", "rising", "peak", "falling"] | None
    model_version: str


class ObservedWeekOut(ApiModel):
    """La valeur observée d'une semaine, pour tracer la courbe avant la prévision."""

    region_code: str
    week: str
    value: float
