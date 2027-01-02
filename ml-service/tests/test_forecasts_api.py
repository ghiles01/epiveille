"""Routes GET /forecasts et /forecasts/history (api/routers/forecasts.py). Vraie base. (T3)

Les semaines de test sont en 2010 : asOf exclut tout ce que la base contient déjà.
"""

from __future__ import annotations

from datetime import date

import pandas as pd
import pytest

from epiveille_ml.api.main import app
from epiveille_ml.api.routers.signals import get_session
from epiveille_ml.db.repositories.forecasts import save_forecasts
from epiveille_ml.db.repositories.observations import save_snapshot
from epiveille_ml.ml.forecasting.production import CHAMPION
from test_forecasts_repo import make_forecasts

MONDAY = date(2010, 1, 11)
NEXT_MONDAY = date(2010, 1, 18)


@pytest.fixture
def api(client, db_session):
    """L'API, reliée à la session de test (tout est annulé à la fin)."""
    app.dependency_overrides[get_session] = lambda: db_session
    yield client
    app.dependency_overrides.pop(get_session, None)


def make_observations(values: dict[str, float]) -> pd.DataFrame:
    """La série attendue (région 84, tous âges), entourée de lignes à ne pas renvoyer."""
    rows = []
    for week, value in values.items():
        rows += [
            ("84", week, "urgences_taux", "tous", value),
            ("84", week, "urgences_taux", "65+", 9999.0),
            ("84", week, "sos_taux", "tous", 9999.0),
            ("11", week, "urgences_taux", "tous", 9999.0),
        ]
    return pd.DataFrame(rows, columns=["region_code", "week", "indicator", "age_group", "value"])


def test_latest_forecasts_in_camel_case(api, db_session):
    save_forecasts(db_session, make_forecasts("2010-S01"), MONDAY, CHAMPION)

    response = api.get("/forecasts", params={"region": "84", "asOf": MONDAY.isoformat()})

    assert response.status_code == 200
    assert [item["horizonWeeks"] for item in response.json()] == [1, 2]
    assert response.json()[0] == {
        "regionCode": "84",
        "regionName": "Auvergne-Rhône-Alpes",
        "originWeek": "2010-S01",
        "week": "2010-S02",
        "horizonWeeks": 1,
        "value": 10.0,
        "lower": 9.0,
        "upper": 11.0,
        "phase": None,
        "modelVersion": CHAMPION,
    }


def test_all_regions_for_one_horizon(api, db_session):
    save_forecasts(db_session, make_forecasts("2010-S01"), MONDAY, CHAMPION)

    items = api.get("/forecasts", params={"horizon": 2, "asOf": MONDAY.isoformat()}).json()

    assert [(item["regionCode"], item["week"]) for item in items] == [
        ("11", "2010-S03"),
        ("84", "2010-S03"),
    ]


def test_only_all_ages_are_returned(api, db_session):
    seniors = make_forecasts("2010-S01", 50.0).assign(age_group="65+")
    table = pd.concat([make_forecasts("2010-S01"), seniors])
    save_forecasts(db_session, table, MONDAY, CHAMPION)

    items = api.get("/forecasts", params={"asOf": MONDAY.isoformat()}).json()

    assert len(items) == 4
    assert {item["value"] for item in items} == {10.0}


def test_forecasts_made_later_are_not_visible(api, db_session):
    save_forecasts(db_session, make_forecasts("2010-S01"), MONDAY, CHAMPION)
    save_forecasts(db_session, make_forecasts("2010-S02"), NEXT_MONDAY, CHAMPION)

    before = api.get("/forecasts", params={"asOf": MONDAY.isoformat()}).json()
    after = api.get("/forecasts", params={"asOf": NEXT_MONDAY.isoformat()}).json()

    assert {item["originWeek"] for item in before} == {"2010-S01"}
    assert {item["originWeek"] for item in after} == {"2010-S02"}


def test_nothing_forecast_yet_is_an_empty_list(api):
    response = api.get("/forecasts", params={"asOf": "2009-01-05"})
    assert response.status_code == 200
    assert response.json() == []


def test_history_keeps_the_last_weeks_in_order(api, db_session):
    table = make_observations({"2009-S52": 1.0, "2009-S53": 2.0, "2010-S01": 3.0})
    save_snapshot(db_session, "odisse", MONDAY, b"t3-a", table)

    response = api.get(
        "/forecasts/history", params={"region": "84", "weeks": 2, "asOf": MONDAY.isoformat()}
    )

    assert response.status_code == 200
    assert response.json() == [
        {"regionCode": "84", "week": "2009-S53", "value": 2.0},
        {"regionCode": "84", "week": "2010-S01", "value": 3.0},
    ]


def test_history_ignores_data_collected_later(api, db_session):
    save_snapshot(db_session, "odisse", MONDAY, b"t3-a", make_observations({"2010-S01": 3.0}))
    revised = make_observations({"2010-S01": 4.0, "2010-S02": 5.0})
    save_snapshot(db_session, "odisse", NEXT_MONDAY, b"t3-b", revised)

    params = {"region": "84", "asOf": MONDAY.isoformat()}
    items = api.get("/forecasts/history", params=params).json()

    assert [(item["week"], item["value"]) for item in items] == [("2010-S01", 3.0)]


@pytest.mark.parametrize("path", ["/forecasts", "/forecasts/history"])
def test_unknown_region_is_refused(api, path):
    response = api.get(path, params={"region": "99"})
    assert response.status_code == 422
    assert "région inconnu" in response.json()["detail"]


def test_horizon_out_of_range_is_refused(api):
    assert api.get("/forecasts", params={"horizon": 3}).status_code == 422
