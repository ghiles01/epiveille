"""Signaux de veille : enregistrer ceux de la semaine, relire ce qui était connu. (T18)"""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from epiveille_ml.db.models import Signal

if TYPE_CHECKING:
    import pandas as pd
    from sqlalchemy.orm import Session

# Ce que fournit la veille (veille/signals.py) plus la sortie du classifieur.
SAVED_COLUMNS = [
    "source",
    "kind",
    "published_on",
    "title",
    "summary",
    "url",
    "region_code",
    "probability",
    "relevant",
]
READ_COLUMNS = ["first_seen", *SAVED_COLUMNS, "classifier"]


def save_signals(session: Session, signals: pd.DataFrame, as_of: date, classifier: str) -> int:
    """Enregistre les signaux classés. Renvoie le nombre de signaux nouveaux.

    Un signal déjà enregistré (même adresse) est laissé tel quel : sa date de première
    collecte (first_seen) et son classement d'origine sont gardés. Relancer le cycle ne crée
    donc pas de doublons. Le commit est fait par l'appelant.
    """
    if signals.empty:
        return 0
    rows = []
    for record in signals[SAVED_COLUMNS].to_dict(orient="records"):
        region = record["region_code"]
        rows.append(
            {
                **record,
                "summary": record["summary"] or "",
                "region_code": region if isinstance(region, str) and region else None,
                "probability": float(record["probability"]),
                "relevant": bool(record["relevant"]),
                "first_seen": as_of,
                "classifier": classifier,
            }
        )
    statement = (
        insert(Signal)
        .values(rows)
        .on_conflict_do_nothing(index_elements=["url"])
        .returning(Signal.id)
    )
    return len(session.execute(statement).all())


def known_signals(
    session: Session,
    as_of: date,
    since: date | None = None,
    relevant_only: bool = False,
    region_code: str | None = None,
    limit: int | None = None,
) -> pd.DataFrame:
    """Les signaux connus à as_of (vus pour la première fois au plus tard ce jour-là).

    since : seulement ceux vus depuis cette date (par exemple la semaine écoulée).
    relevant_only : seulement les signaux jugés pertinents.
    region_code : les signaux de cette région, plus les signaux nationaux (sans région).
    Les plus récents d'abord, puis les plus probablement pertinents.
    """
    import pandas as pd

    query = select(*(getattr(Signal, name) for name in READ_COLUMNS)).where(
        Signal.first_seen <= as_of
    )
    if since is not None:
        query = query.where(Signal.first_seen >= since)
    if relevant_only:
        query = query.where(Signal.relevant.is_(True))
    if region_code is not None:
        query = query.where((Signal.region_code == region_code) | Signal.region_code.is_(None))
    query = query.order_by(
        Signal.first_seen.desc(), Signal.probability.desc(), Signal.published_on.desc()
    )
    if limit is not None:
        query = query.limit(limit)
    return pd.DataFrame(session.execute(query).all(), columns=READ_COLUMNS)


__all__ = ["READ_COLUMNS", "SAVED_COLUMNS", "known_signals", "save_signals"]
