"""Collecte et instantanés (data/collect.py, db/repositories/observations.py).

Tests avec une vraie base PostgreSQL (fixture db_session), sans Internet : le téléchargement
est remplacé par l'extrait du vrai fichier Sentinelles.
"""

from datetime import date
from pathlib import Path

import pytest

from epiveille_ml.core.errors import DataValidationError
from epiveille_ml.data.collect import collect
from epiveille_ml.data.connectors.sentinelles import SentinellesConnector
from epiveille_ml.db.models import Snapshot
from epiveille_ml.db.repositories import observations as repo

SAMPLE = (Path(__file__).parent / "data" / "sentinelles_extrait.csv").read_bytes()


@pytest.fixture
def fake_download(monkeypatch):
    """Le « site » renvoie l'extrait ; on peut changer son contenu pendant le test."""
    content = {"bytes": SAMPLE}
    monkeypatch.setattr(SentinellesConnector, "download", lambda self: content["bytes"])
    return content


@pytest.fixture
def db_session(db_session):
    """La session de conftest.py, sans les instantanés déjà en base (vraies collectes).

    Ils sont effacés dans la transaction du test (les observations suivent, ON DELETE
    CASCADE) et reviennent au rollback de fin de test : la vraie base n'est pas touchée.
    """
    from sqlalchemy import delete

    db_session.execute(delete(Snapshot))
    return db_session


def test_collect_saves_a_snapshot(db_session, fake_download):
    result = collect("sentinelles", as_of=date(2026, 11, 29), session=db_session)

    assert result.created
    assert result.rows == 8
    assert result.last_week == "2026-S47"
    table = repo.load_observations(db_session, result.snapshot_id)
    assert len(table) == 8
    assert table.iloc[0].to_dict() == {
        "region_code": "84",
        "week": "2025-S52",
        "indicator": "sentinelles_inc100",
        "age_group": "tous",
        "value": 762.0,
    }
    snapshot = repo.latest_snapshot(db_session, "sentinelles")
    assert repo.raw_file(snapshot) == SAMPLE  # le fichier brut est conservé tel quel


def test_same_file_is_not_saved_twice(db_session, fake_download):
    first = collect("sentinelles", as_of=date(2026, 11, 29), session=db_session)
    second = collect("sentinelles", as_of=date(2026, 11, 30), session=db_session)
    assert second.snapshot_id == first.snapshot_id
    assert not second.created


def test_a_new_file_makes_a_new_snapshot(db_session, fake_download):
    first = collect("sentinelles", as_of=date(2026, 11, 29), session=db_session)
    fake_download["bytes"] = SAMPLE + b"202648,3,1,1,1,140,1,1,44,GRAND EST\n"
    second = collect("sentinelles", as_of=date(2026, 12, 6), session=db_session)

    assert second.created
    assert second.snapshot_id != first.snapshot_id
    # L'ancien instantané est intact : on sait toujours ce qui était connu le 29 novembre.
    assert len(repo.load_observations(db_session, first.snapshot_id)) == 8
    assert len(repo.load_observations(db_session, second.snapshot_id)) == 9


def test_latest_snapshot_known_at_a_date(db_session, fake_download):
    november = collect("sentinelles", as_of=date(2026, 11, 29), session=db_session)
    fake_download["bytes"] = SAMPLE + b"202648,3,1,1,1,140,1,1,44,GRAND EST\n"
    collect("sentinelles", as_of=date(2026, 12, 6), session=db_session)

    known = repo.latest_snapshot(db_session, "sentinelles", as_of=date(2026, 12, 1))
    assert known.id == november.snapshot_id


def test_nothing_known_yet_is_refused(db_session, fake_download):
    with pytest.raises(DataValidationError, match="aucune donnée"):
        collect("sentinelles", as_of=date(2020, 1, 1), session=db_session)


def test_unknown_source():
    with pytest.raises(DataValidationError, match="Source inconnue"):
        collect("meteo", as_of=date(2026, 11, 29))


def test_collect_odisse(db_session, monkeypatch):
    from epiveille_ml.data.connectors.odisse import OdisseConnector

    sample = (Path(__file__).parent / "data" / "odisse_extrait.csv").read_bytes()
    monkeypatch.setattr(OdisseConnector, "download", lambda self: sample)
    result = collect("odisse", as_of=date(2026, 12, 2), session=db_session)

    assert result.created
    table = repo.load_observations(db_session, result.snapshot_id)
    assert set(table["indicator"]) == {"urgences_taux", "hospit_taux", "sos_taux"}
    assert len(table) == result.rows == 13


def test_known_observations_combine_sources_as_of_a_date(db_session, fake_download, monkeypatch):
    from epiveille_ml.data.connectors.odisse import OdisseConnector

    odisse = (Path(__file__).parent / "data" / "odisse_extrait.csv").read_bytes()
    monkeypatch.setattr(OdisseConnector, "download", lambda self: odisse)
    collect("sentinelles", as_of=date(2026, 11, 29), session=db_session)
    collect("odisse", as_of=date(2026, 12, 2), session=db_session)

    before = repo.load_known_observations(db_session, as_of=date(2026, 11, 30))
    assert set(before["indicator"]) == {"sentinelles_inc100"}  # Odissé collecté plus tard
    after = repo.load_known_observations(db_session, as_of=date(2026, 12, 2))
    assert len(after) == 8 + 13
