"""Enregistrement des signaux de veille (db/repositories/signals.py). Avec une vraie base. (T18)"""

from __future__ import annotations

from datetime import date

import pandas as pd

from epiveille_ml.db.repositories import signals as repo

# Dates anciennes : la base de développement peut déjà contenir de vrais signaux récents.
MONDAY = date(2020, 1, 6)
NEXT_MONDAY = date(2020, 1, 13)


def make_signals(*items: tuple[str, str | None, float]) -> pd.DataFrame:
    """Un signal par (adresse, région, probabilité) ; pertinent si probabilité >= 0,5."""
    return pd.DataFrame(
        [
            {
                "source": "franceinfo_sante",
                "kind": "actualite",
                "published_on": MONDAY,
                "title": f"Titre {url}",
                "summary": "",
                "url": f"https://exemple.fr/{url}",
                "region_code": region,
                "probability": probability,
                "relevant": probability >= 0.5,
            }
            for url, region, probability in items
        ]
    )


def test_saved_signals_can_be_read_back(db_session):
    saved = repo.save_signals(
        db_session, make_signals(("a", "53", 0.9), ("b", None, 0.1)), MONDAY, "bilstm:run-1"
    )
    assert saved == 2

    table = repo.known_signals(db_session, MONDAY)
    assert list(table.columns) == repo.READ_COLUMNS
    first = table.iloc[0]
    assert first["url"] == "https://exemple.fr/a"  # le plus probablement pertinent d'abord
    assert first["region_code"] == "53"
    assert first["relevant"]
    assert first["first_seen"] == MONDAY
    assert first["classifier"] == "bilstm:run-1"
    assert pd.isna(table.iloc[1]["region_code"])  # signal national


def test_a_signal_seen_again_keeps_its_first_date(db_session):
    repo.save_signals(db_session, make_signals(("a", None, 0.9)), MONDAY, "bilstm:run-1")
    saved = repo.save_signals(
        db_session, make_signals(("a", None, 0.2), ("c", None, 0.8)), NEXT_MONDAY, "bilstm:run-2"
    )

    assert saved == 1  # seulement le nouveau
    table = repo.known_signals(db_session, NEXT_MONDAY).set_index("url")
    assert len(table) == 2
    old = table.loc["https://exemple.fr/a"]
    assert old["first_seen"] == MONDAY
    assert old["probability"] == 0.9  # classement d'origine gardé


def test_nothing_from_the_future(db_session):
    repo.save_signals(db_session, make_signals(("a", None, 0.9)), MONDAY, "k")
    repo.save_signals(db_session, make_signals(("futur", None, 0.9)), NEXT_MONDAY, "k")

    assert repo.known_signals(db_session, MONDAY)["url"].tolist() == ["https://exemple.fr/a"]
    since = repo.known_signals(db_session, NEXT_MONDAY, since=date(2020, 1, 7))
    assert since["url"].tolist() == ["https://exemple.fr/futur"]


def test_filters_relevant_and_region(db_session):
    repo.save_signals(
        db_session,
        make_signals(
            ("bzh", "53", 0.9), ("idf", "11", 0.9), ("nat", None, 0.7), ("non", None, 0.1)
        ),
        MONDAY,
        "k",
    )

    relevant = repo.known_signals(db_session, MONDAY, relevant_only=True)
    assert "https://exemple.fr/non" not in set(relevant["url"])
    bretagne = repo.known_signals(db_session, MONDAY, relevant_only=True, region_code="53")
    assert set(bretagne["url"]) == {"https://exemple.fr/bzh", "https://exemple.fr/nat"}
    assert len(repo.known_signals(db_session, MONDAY, limit=2)) == 2


def test_nothing_to_save(db_session):
    assert repo.save_signals(db_session, make_signals(), MONDAY, "k") == 0
    assert repo.known_signals(db_session, MONDAY).empty
