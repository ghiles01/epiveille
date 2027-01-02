"""Prévisions : enregistrer celles du cycle hebdomadaire, relire les plus récentes. (T4)"""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import delete, func, insert, select

from epiveille_ml.db.models import Forecast

if TYPE_CHECKING:
    import pandas as pd
    from sqlalchemy.orm import Session

COLUMNS = ["region_code", "age_group", "week", "horizon", "target_week", "q10", "q50", "q90"]


def save_forecasts(session: Session, forecasts: pd.DataFrame, as_of: date, model_key: str) -> int:
    """Enregistre les prévisions d'un modèle. Renvoie le nombre de lignes enregistrées.

    forecasts : la sortie de predict() (colonnes COLUMNS). Les prévisions déjà faites par ce
    modèle depuis les mêmes semaines sont remplacées : relancer le cycle ne crée pas de
    doublons. Le commit est fait par l'appelant.
    """
    if forecasts.empty:
        return 0
    weeks = sorted(forecasts["week"].unique())
    session.execute(
        delete(Forecast).where(Forecast.model_key == model_key, Forecast.week.in_(weeks))
    )
    rows = [
        {
            **record,
            "horizon": int(record["horizon"]),
            "model_key": model_key,
            "as_of": as_of,
        }
        for record in forecasts[COLUMNS].to_dict(orient="records")
    ]
    session.execute(insert(Forecast), rows)
    return len(rows)


def latest_forecasts(
    session: Session,
    model_key: str,
    region_code: str | None = None,
    *,
    as_of: date | None = None,
    age_group: str | None = None,
    horizon: int | None = None,
) -> pd.DataFrame:
    """Les prévisions faites depuis la dernière semaine connue, pour un modèle.

    as_of : seulement les prévisions déjà faites à cette date (pas de fuite du futur).
    region_code, age_group, horizon : filtres facultatifs.
    Tableau vide si rien n'a encore été prévu.
    """
    import pandas as pd

    known = [Forecast.model_key == model_key]
    if as_of is not None:
        known.append(Forecast.as_of <= as_of)
    last_week = session.scalar(select(func.max(Forecast.week)).where(*known))
    if last_week is None:
        return pd.DataFrame(columns=COLUMNS)
    query = select(*(getattr(Forecast, name) for name in COLUMNS)).where(
        *known, Forecast.week == last_week
    )
    if region_code is not None:
        query = query.where(Forecast.region_code == region_code)
    if age_group is not None:
        query = query.where(Forecast.age_group == age_group)
    if horizon is not None:
        query = query.where(Forecast.horizon == horizon)
    query = query.order_by(Forecast.region_code, Forecast.age_group, Forecast.horizon)
    return pd.DataFrame(session.execute(query).all(), columns=COLUMNS)
