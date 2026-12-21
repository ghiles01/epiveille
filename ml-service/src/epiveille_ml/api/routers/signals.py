"""Signaux de veille, collectés et classés par le cycle du lundi. (T18)

La route lit seulement : la collecte et le classement tournent dans le worker
(flows/weekly.py, veille/pipeline.py).
"""

from collections.abc import Iterator
from datetime import date, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from epiveille_ml.api.schemas.signals import SignalOut
from epiveille_ml.core import clock
from epiveille_ml.core.errors import DataValidationError
from epiveille_ml.data.regions import regions

router = APIRouter(prefix="/signals", tags=["veille"])


def get_session() -> Iterator:
    """Une session sur la base, fermée après la requête (remplacée dans les tests)."""
    from epiveille_ml.db.session import SessionLocal

    with SessionLocal() as session:
        yield session


@router.get("", response_model=list[SignalOut], response_model_by_alias=True)
def list_signals(
    session: Annotated[object, Depends(get_session)],
    as_of: Annotated[date | None, Query(alias="asOf")] = None,
    days: Annotated[int, Query(ge=1, le=365)] = 7,
    relevant_only: Annotated[bool, Query(alias="relevantOnly")] = True,
    region: str | None = None,
    limit: Annotated[int, Query(ge=1, le=500)] = 50,
) -> list[SignalOut]:
    """Les signaux vus pendant les « days » jours qui finissent à asOf (par défaut aujourd'hui).

    relevantOnly (par défaut oui) : seulement les signaux jugés pertinents.
    region : code INSEE ; renvoie les signaux de la région et les signaux nationaux.
    Les plus récents d'abord, puis les plus probablement pertinents.
    """
    from epiveille_ml.db.repositories.signals import known_signals

    if region is not None and region not in regions():
        raise DataValidationError(f"region : code de région inconnu ({region}).")
    as_of = as_of or clock.today()
    table = known_signals(
        session,
        as_of,
        since=as_of - timedelta(days=days - 1),
        relevant_only=relevant_only,
        region_code=region,
        limit=limit,
    )
    table = table.astype(object).where(table.notna(), None)  # NaN -> null en JSON
    return [SignalOut(**record) for record in table.to_dict(orient="records")]
