"""Collecte d'une source : télécharger, convertir, enregistrer un instantané. (Lot 1)

Utilisé par les flows backfill (premier chargement) et weekly-cycle (chaque semaine).
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import date

from epiveille_ml.core import clock
from epiveille_ml.core.errors import DataValidationError
from epiveille_ml.data.connectors import odisse, sentinelles
from epiveille_ml.db.repositories import observations as repo

log = logging.getLogger(__name__)

# Les sources collectées : (connecteur, fonction de conversion).
SOURCES = {
    "sentinelles": (sentinelles.SentinellesConnector, sentinelles.parse),
    "odisse": (odisse.OdisseConnector, odisse.parse),
}


@dataclass(frozen=True)
class CollectResult:
    source: str
    snapshot_id: int
    created: bool
    as_of: date
    rows: int
    last_week: str | None


def collect(source: str, as_of: date | None = None, session=None) -> CollectResult:
    """Télécharge la source et enregistre un instantané (sauf si rien n'a changé).

    as_of : date « de la plateforme », par défaut clock.today().
    session : pour les tests ; par défaut une session sur la vraie base.
    """
    if source not in SOURCES:
        raise DataValidationError(f"Source inconnue : {source}")
    as_of = as_of or clock.today()
    connector_class, parser = SOURCES[source]

    raw = connector_class().download()
    table = parser(raw, as_of)
    if table.empty:
        raise DataValidationError(f"{source} : aucune donnée connue au {as_of}.")

    if session is None:
        from epiveille_ml.db.session import SessionLocal

        with SessionLocal() as own_session:
            result = _save(own_session, source, as_of, raw, table)
            own_session.commit()
            return result
    return _save(session, source, as_of, raw, table)


def _save(session, source, as_of, raw, table) -> CollectResult:
    snapshot_id, created = repo.save_snapshot(session, source, as_of, raw, table)
    result = CollectResult(
        source=source,
        snapshot_id=snapshot_id,
        created=created,
        as_of=as_of,
        rows=len(table),
        last_week=str(table["week"].max()),
    )
    if created:
        log.info(
            "Instantané %s n°%s : %s lignes jusqu'à %s",
            source,
            snapshot_id,
            result.rows,
            result.last_week,
        )
    else:
        log.info("Instantané %s inchangé (n°%s) : rien d'enregistré.", source, snapshot_id)
    return result
