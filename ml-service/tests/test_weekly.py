"""Cycle hebdomadaire (flows/weekly.py) et prévision du modèle en service. Sans base ni Prefect.

Les étapes qui touchent Internet, la base ou le backend sont remplacées par des fausses.
"""

from __future__ import annotations

from datetime import date

import pytest

from epiveille_ml.core.errors import DataValidationError
from epiveille_ml.data.collect import SOURCES, CollectResult
from epiveille_ml.flows import weekly
from epiveille_ml.ml.forecasting.production import CHAMPION, forecast_now
from test_forecasting import AGES, REGIONS, synthetic_observations

AS_OF = date(2024, 7, 21)  # dimanche de 2024-S29, dernière semaine des données synthétiques
FAST = {"n_estimators": 50}  # LightGBM réduit : les tests restent rapides


@pytest.fixture(scope="module")
def observations():
    return synthetic_observations()


class FakeSteps:
    """Remplace collecte, base et backend ; garde ce qu'on leur a passé."""

    def __init__(self, observations, failing=(), veille_error=None):
        self.observations = observations
        self.failing = set(failing)
        self.veille_error = veille_error
        self.saved = None
        self.events = []
        self.veille_dates = []

    def collect(self, source, as_of):
        if source in self.failing:
            raise ConnectionError("site injoignable")
        return CollectResult(source, 7, True, as_of, 100, "2024-S29")

    def load(self, as_of):
        return self.observations

    def save(self, forecasts, as_of, model_key):
        self.saved = (forecasts, as_of, model_key)
        return len(forecasts)

    def notify(self, event, payload):
        self.events.append((event, payload))
        return True

    def veille(self, as_of):
        self.veille_dates.append(as_of)
        if self.veille_error:
            raise self.veille_error
        return {"signals": 3, "relevant": 1}

    def run(self, **kwargs):
        return weekly.run_cycle(
            AS_OF,
            model_params=FAST,
            collect_source=self.collect,
            load_observations=self.load,
            save_forecasts=self.save,
            notify=self.notify,
            veille=self.veille,
            **kwargs,
        )


def test_forecast_now_predicts_every_series_at_each_horizon(observations):
    forecast = forecast_now(observations, params=FAST)
    assert len(forecast) == len(REGIONS) * len(AGES) * 2
    assert set(forecast["horizon"]) == {1, 2}
    assert (forecast["week"] == "2024-S29").all()
    assert set(forecast["target_week"]) == {"2024-S30", "2024-S31"}
    assert (forecast["q10"] <= forecast["q50"]).all()
    assert (forecast["q50"] <= forecast["q90"]).all()


def test_cycle_saves_forecasts_and_notifies_the_backend(observations):
    steps = FakeSteps(observations)
    summary = steps.run()

    forecasts, as_of, model_key = steps.saved
    assert as_of == AS_OF
    assert model_key == CHAMPION
    assert len(forecasts) == len(REGIONS) * len(AGES) * 2

    assert steps.events == [(weekly.EVENT, summary)]
    assert summary["forecasts"] == len(forecasts)
    assert summary["lastWeek"] == "2024-S29"
    assert summary["regions"] == len(REGIONS)
    assert summary["horizons"] == [1, 2]
    assert summary["newData"] is True
    assert summary["stale"] is False
    assert summary["backendNotified"] is True
    assert [item["source"] for item in summary["sources"]] == list(SOURCES)


def test_cycle_runs_the_veille_and_reports_it(observations):
    steps = FakeSteps(observations)
    summary = steps.run()
    assert steps.veille_dates == [AS_OF]
    assert summary["veille"] == {"signals": 3, "relevant": 1}


def test_a_broken_veille_does_not_stop_the_cycle(observations):
    steps = FakeSteps(observations, veille_error=ConnectionError("réseau coupé"))
    summary = steps.run()
    assert summary["veille"] == {"error": "réseau coupé"}
    assert summary["forecasts"] > 0
    assert summary["backendNotified"] is True


def test_a_broken_source_does_not_stop_the_cycle(observations):
    steps = FakeSteps(observations, failing={"sentinelles"})
    summary = steps.run()

    broken = next(item for item in summary["sources"] if item["source"] == "sentinelles")
    assert "injoignable" in broken["error"]
    assert summary["forecasts"] > 0


def test_cycle_stops_when_no_source_can_be_collected(observations):
    steps = FakeSteps(observations, failing=set(SOURCES))
    with pytest.raises(DataValidationError, match="Aucune source"):
        steps.run()
    assert steps.saved is None
    assert steps.events == []


def test_cycle_stops_without_the_target_indicator(observations):
    without_target = observations[observations["indicator"] != "urgences_taux"]
    steps = FakeSteps(without_target)
    with pytest.raises(DataValidationError, match="urgences_taux"):
        steps.run()
    assert steps.saved is None


def test_old_data_is_flagged_as_stale(observations):
    summary = weekly.check(observations, date(2024, 9, 30))
    assert summary == {"lastWeek": "2024-S29", "stale": True}
    assert weekly.check(observations, AS_OF)["stale"] is False


def test_the_cycle_is_scheduled_every_monday():
    from prefect.schedules import Cron

    schedule = Cron(weekly.WEEKLY_CRON, timezone="Europe/Paris")
    assert schedule.cron.split()[-1] == "1"  # 1 = lundi
