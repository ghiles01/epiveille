"""Instantanés et observations : enregistrer une collecte, relire ce qui était connu à une date."""

from __future__ import annotations

import gzip
import hashlib
from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import insert, select

from epiveille_ml.db.models import Observation, Snapshot

if TYPE_CHECKING:
    import pandas as pd
    from sqlalchemy.orm import Session

COLUMNS = ["region_code", "week", "indicator", "age_group", "value"]


def save_snapshot(
    session: Session, source: str, as_of: date, raw: bytes, table: pd.DataFrame
) -> tuple[int, bool]:
    """Enregistre une collecte. Renvoie (identifiant de l'instantané, créé ou non).

    Si le fichier brut est identique au dernier instantané de la source, rien n'est ajouté :
    on renvoie l'instantané existant. Le commit est fait par l'appelant.
    """
    digest = hashlib.sha256(raw).hexdigest()
    last = latest_snapshot(session, source)
    if last is not None and last.sha256 == digest:
        return last.id, False

    snapshot = Snapshot(
        source=source,
        as_of=as_of,
        row_count=len(table),
        sha256=digest,
        raw_gzip=gzip.compress(raw),
    )
    session.add(snapshot)
    session.flush()  # attribue snapshot.id

    rows = [
        {**record, "snapshot_id": snapshot.id}
        for record in table[COLUMNS].to_dict(orient="records")
    ]
    if rows:
        session.execute(insert(Observation), rows)
    return snapshot.id, True


def latest_snapshot(session: Session, source: str, as_of: date | None = None) -> Snapshot | None:
    """Le dernier instantané d'une source. Avec as_of : le dernier connu à cette date."""
    query = select(Snapshot).where(Snapshot.source == source)
    if as_of is not None:
        query = query.where(Snapshot.as_of <= as_of)
    return session.scalars(query.order_by(Snapshot.as_of.desc(), Snapshot.id.desc())).first()


def load_observations(session: Session, snapshot_id: int) -> pd.DataFrame:
    """Les observations d'un instantané, au format commun, triées par semaine et région."""
    import pandas as pd

    query = (
        select(*(getattr(Observation, name) for name in COLUMNS))
        .where(Observation.snapshot_id == snapshot_id)
        .order_by(Observation.week, Observation.region_code)
    )
    return pd.DataFrame(session.execute(query).all(), columns=COLUMNS)


def load_known_observations(
    session: Session, as_of: date, sources: tuple[str, ...] = ("sentinelles", "odisse")
) -> pd.DataFrame:
    """Les observations de toutes les sources, telles que connues à la date as_of.

    Pour chaque source : son dernier instantané collecté au plus tard à as_of.
    Une source jamais collectée à cette date est simplement absente.
    """
    import pandas as pd

    tables = []
    for source in sources:
        snapshot = latest_snapshot(session, source, as_of=as_of)
        if snapshot is not None:
            tables.append(load_observations(session, snapshot.id))
    if not tables:
        return pd.DataFrame(columns=COLUMNS)
    return pd.concat(tables, ignore_index=True)


def known_series(
    session: Session,
    source: str,
    as_of: date,
    *,
    indicator: str,
    region_code: str,
    age_group: str = "tous",
    weeks: int = 20,
) -> pd.DataFrame:
    """Les dernières semaines d'un indicateur pour une région (colonnes week et value).

    Lit le dernier instantané de la source connu à as_of. Semaines triées de la plus ancienne
    à la plus récente ; tableau vide si la source n'a jamais été collectée à cette date.
    """
    import pandas as pd

    columns = ["week", "value"]
    snapshot = latest_snapshot(session, source, as_of=as_of)
    if snapshot is None:
        return pd.DataFrame(columns=columns)
    query = (
        select(Observation.week, Observation.value)
        .where(
            Observation.snapshot_id == snapshot.id,
            Observation.indicator == indicator,
            Observation.region_code == region_code,
            Observation.age_group == age_group,
            Observation.value.is_not(None),
        )
        .order_by(Observation.week.desc())
        .limit(weeks)
    )
    table = pd.DataFrame(session.execute(query).all(), columns=columns)
    return table.iloc[::-1].reset_index(drop=True)


def raw_file(snapshot: Snapshot) -> bytes:
    """Le fichier brut d'un instantané, décompressé."""
    return gzip.decompress(snapshot.raw_gzip)
