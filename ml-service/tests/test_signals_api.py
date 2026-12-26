"""Route GET /signals (api/routers/signals.py). Avec une vraie base. (T18)"""

from __future__ import annotations

from datetime import date

import pytest

from epiveille_ml.api.main import app
from epiveille_ml.api.routers.signals import get_session
from epiveille_ml.db.repositories import signals as repo
from test_signals_repo import MONDAY, NEXT_MONDAY, make_signals


@pytest.fixture
def api(client, db_session):
    """L'API, reliée à la session de test (tout est annulé à la fin)."""
    app.dependency_overrides[get_session] = lambda: db_session
    yield client
    app.dependency_overrides.pop(get_session, None)


def test_relevant_signals_of_the_week_in_camel_case(api, db_session):
    repo.save_signals(
        db_session, make_signals(("a", "53", 0.9), ("b", None, 0.2)), MONDAY, "bilstm:run-1"
    )

    response = api.get("/signals", params={"asOf": MONDAY.isoformat()})

    assert response.status_code == 200
    (signal,) = response.json()  # le non pertinent est écarté par défaut
    assert signal == {
        "firstSeen": "2020-01-06",
        "publishedOn": MONDAY.isoformat(),
        "source": "franceinfo_sante",
        "kind": "actualite",
        "title": "Titre a",
        "summary": "",
        "url": "https://exemple.fr/a",
        "regionCode": "53",
        "probability": 0.9,
        "relevant": True,
        "classifier": "bilstm:run-1",
    }


def test_all_signals_national_ones_have_no_region(api, db_session):
    repo.save_signals(db_session, make_signals(("a", "53", 0.9), ("b", None, 0.2)), MONDAY, "k")

    response = api.get("/signals", params={"asOf": MONDAY.isoformat(), "relevantOnly": False})

    by_url = {item["url"]: item for item in response.json()}
    assert len(by_url) == 2
    assert by_url["https://exemple.fr/b"]["regionCode"] is None


def test_window_of_days_and_no_future(api, db_session):
    repo.save_signals(db_session, make_signals(("vieux", None, 0.9)), MONDAY, "k")
    repo.save_signals(db_session, make_signals(("neuf", None, 0.9)), NEXT_MONDAY, "k")

    week = api.get("/signals", params={"asOf": NEXT_MONDAY.isoformat(), "days": 7}).json()
    assert [item["url"] for item in week] == ["https://exemple.fr/neuf"]
    before = api.get("/signals", params={"asOf": date(2020, 1, 10).isoformat(), "days": 30})
    assert [item["url"] for item in before.json()] == ["https://exemple.fr/vieux"]


def test_unknown_region_is_refused(api):
    response = api.get("/signals", params={"region": "99"})
    assert response.status_code == 422
    assert "région inconnu" in response.json()["detail"]
