"""Enregistrement des prévisions (db/repositories/forecasts.py). Avec une vraie base."""

from __future__ import annotations

from datetime import date

import pandas as pd

from epiveille_ml.db.repositories import forecasts as repo


def make_forecasts(week: str, value: float = 10.0) -> pd.DataFrame:
    rows = []
    for region in ("84", "11"):
        for horizon, target in ((1, "S02"), (2, "S03")):
            rows.append(
                {
                    "region_code": region,
                    "age_group": "tous",
                    "week": week,
                    "horizon": horizon,
                    "target_week": f"{week[:4]}-{target}",
                    "q10": value - 1,
                    "q50": value,
                    "q90": value + 1,
                }
            )
    return pd.DataFrame(rows)


def test_saved_forecasts_can_be_read_back(db_session):
    count = repo.save_forecasts(db_session, make_forecasts("2026-S01"), date(2026, 1, 5), "m")
    assert count == 4

    table = repo.latest_forecasts(db_session, "m")
    assert len(table) == 4
    assert table.iloc[0].to_dict() == {
        "region_code": "11",
        "age_group": "tous",
        "week": "2026-S01",
        "horizon": 1,
        "target_week": "2026-S02",
        "q10": 9.0,
        "q50": 10.0,
        "q90": 11.0,
    }
    assert set(repo.latest_forecasts(db_session, "m", region_code="84")["region_code"]) == {"84"}


def test_running_again_replaces_instead_of_duplicating(db_session):
    repo.save_forecasts(db_session, make_forecasts("2026-S01"), date(2026, 1, 5), "m")
    repo.save_forecasts(db_session, make_forecasts("2026-S01", 20.0), date(2026, 1, 6), "m")

    table = repo.latest_forecasts(db_session, "m")
    assert len(table) == 4
    assert (table["q50"] == 20.0).all()


def test_latest_means_the_most_recent_starting_week(db_session):
    repo.save_forecasts(db_session, make_forecasts("2026-S01"), date(2026, 1, 5), "m")
    repo.save_forecasts(db_session, make_forecasts("2026-S02"), date(2026, 1, 12), "m")
    repo.save_forecasts(db_session, make_forecasts("2026-S09"), date(2026, 3, 2), "autre")

    assert set(repo.latest_forecasts(db_session, "m")["week"]) == {"2026-S02"}


def test_nothing_forecast_yet(db_session):
    assert repo.latest_forecasts(db_session, "jamais").empty
