"""Prévisions calculées par le cycle hebdomadaire, et semaines observées qui les précèdent. (T3)

Ces routes lisent seulement : le calcul tourne dans le worker (flows/weekly.py).
"""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from epiveille_ml.api.routers.signals import get_session
from epiveille_ml.api.schemas.forecasts import ForecastOut, ObservedWeekOut
from epiveille_ml.core import clock
from epiveille_ml.core.errors import DataValidationError
from epiveille_ml.data.regions import regions

router = APIRouter(prefix="/forecasts", tags=["prévisions"])

AGE_GROUP = "tous"


def _check_region(region: str) -> None:
    if region not in regions():
        raise DataValidationError(f"region : code de région inconnu ({region}).")


@router.get("", response_model=list[ForecastOut])
def latest(
    session: Annotated[object, Depends(get_session)],
    region: str | None = None,
    horizon: Annotated[int | None, Query(ge=1, le=2)] = None,
    as_of: Annotated[date | None, Query(alias="asOf")] = None,
) -> list[ForecastOut]:
    """Les dernières prévisions du modèle en service, connues à asOf (par défaut aujourd'hui).

    region : code INSEE, toutes les régions par défaut. horizon : 1 ou 2 semaines, les deux par
    défaut. Liste vide si le cycle hebdomadaire n'a encore rien prévu.
    """
    from epiveille_ml.db.repositories.forecasts import latest_forecasts
    from epiveille_ml.ml.forecasting.production import CHAMPION

    if region is not None:
        _check_region(region)
    table = latest_forecasts(
        session,
        CHAMPION,
        region_code=region,
        as_of=as_of or clock.today(),
        age_group=AGE_GROUP,
        horizon=horizon,
    )
    names = regions()
    return [
        ForecastOut(
            region_code=row.region_code,
            region_name=names[row.region_code],
            origin_week=row.week,
            week=row.target_week,
            horizon_weeks=row.horizon,
            value=row.q50,
            lower=row.q10,
            upper=row.q90,
            phase=None,
            model_version=CHAMPION,
        )
        for row in table.itertuples(index=False)
    ]


@router.get("/history", response_model=list[ObservedWeekOut])
def history(
    session: Annotated[object, Depends(get_session)],
    region: str,
    weeks: Annotated[int, Query(ge=1, le=260)] = 20,
    as_of: Annotated[date | None, Query(alias="asOf")] = None,
) -> list[ObservedWeekOut]:
    """Les dernières semaines observées d'une région, de la plus ancienne à la plus récente.

    Même indicateur que la prévision, tel qu'il était connu à asOf (par défaut aujourd'hui).
    """
    from epiveille_ml.data.epidemic.forecast_table import TARGET
    from epiveille_ml.db.repositories.observations import known_series

    _check_region(region)
    table = known_series(
        session,
        "odisse",
        as_of or clock.today(),
        indicator=TARGET,
        region_code=region,
        age_group=AGE_GROUP,
        weeks=weeks,
    )
    return [
        ObservedWeekOut(region_code=region, week=row.week, value=row.value)
        for row in table.itertuples(index=False)
    ]
