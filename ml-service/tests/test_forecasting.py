"""Modèles de prévision et backtest (ml/forecasting). Données synthétiques, sans base."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from epiveille_ml.core import registry
from epiveille_ml.core.errors import DataValidationError, InvalidParamsError
from epiveille_ml.core.interfaces import Forecaster
from epiveille_ml.data.epidemic import calendar
from epiveille_ml.ml.forecasting.backtest import backtest
from epiveille_ml.ml.forecasting.base import parse_quantiles
from epiveille_ml.ml.forecasting.baselines import Persistence, SeasonalMean

REGIONS = ("84", "11", "24")
AGES = ("tous", "65+")
INDICATORS = ("urgences_taux", "hospit_taux", "sos_taux")


def synthetic_observations(first_season: int = 2018, last_season: int = 2023, seed: int = 0):
    """Une épidémie par saison (pic vers la semaine 6), différente selon la saison et la région."""
    rng = np.random.default_rng(seed)
    rows = []
    for start in range(first_season, last_season + 1):
        week = f"{start}-S30"
        end = f"{start + 1}-S29"
        peak = 18 + rng.integers(-3, 4)  # position du pic dans la saison
        height = rng.uniform(4, 10)
        while calendar.monday(week) <= calendar.monday(end):
            position = calendar.week_of_season(week)
            for i, region in enumerate(REGIONS):
                level = 1 + height * (1 + 0.1 * i) * np.exp(-((position - peak) ** 2) / 18)
                for age in AGES:
                    factor = 1.0 if age == "tous" else 1.6
                    for indicator in INDICATORS:
                        noise = rng.normal(0, 0.2)
                        value = max(
                            level * factor * (0.5 if indicator != "urgences_taux" else 1) + noise, 0
                        )
                        rows.append((region, week, indicator, age, float(value)))
                rows.append((region, week, "sentinelles_inc100", "tous", float(level * 50)))
            week = calendar.shift(week, 1)
    return pd.DataFrame(rows, columns=["region_code", "week", "indicator", "age_group", "value"])


@pytest.fixture(scope="module")
def observations():
    return synthetic_observations()


@pytest.mark.parametrize("key", ["persistence", "seasonal_mean", "lightgbm_quantile"])
def test_models_are_registered_and_implemented(key):
    info = registry.get("forecasting", key)
    assert info.implemented
    assert isinstance(registry.create("forecasting", key), Forecaster)


def test_predict_gives_one_row_per_series_and_horizon_with_ordered_quantiles(observations):
    model = Persistence().fit(observations)
    forecast = model.predict(2)
    assert len(forecast) == len(REGIONS) * len(AGES) * 2
    assert list(forecast.columns) == [
        "region_code",
        "age_group",
        "week",
        "horizon",
        "target_week",
        "q10",
        "q50",
        "q90",
    ]
    assert (forecast["q10"] <= forecast["q50"]).all()
    assert (forecast["q50"] <= forecast["q90"]).all()
    assert (forecast["q10"] >= 0).all()
    last = observations["week"].max()
    assert set(forecast["week"]) == {last}
    assert set(forecast.loc[forecast["horizon"] == 2, "target_week"]) == {calendar.shift(last, 2)}


def test_persistence_point_is_the_current_value(observations):
    model = Persistence().fit(observations)
    rows = pd.DataFrame({"urgences_taux": [3.0, 7.5]})
    assert list(model._point(rows, observations, 1)) == [3.0, 7.5]


def test_seasonal_mean_averages_the_same_week_of_past_years():
    rows = []
    for year, value in ((2021, 2.0), (2022, 4.0), (2023, 6.0)):
        rows.append(("84", f"{year}-S03", "urgences_taux", "tous", value))
    past = pd.DataFrame(rows, columns=["region_code", "week", "indicator", "age_group", "value"])
    origin = pd.DataFrame(
        {"region_code": ["84"], "age_group": ["tous"], "week": ["2024-S02"], "urgences_taux": [9.0]}
    )
    # Cible : 2024-S03. Deux saisons : 2023 et 2022 -> (6 + 4) / 2.
    assert SeasonalMean(seasons=2)._point(origin, past, 1)[0] == 5.0
    # Aucune valeur passée pour cette semaine : on garde la valeur actuelle.
    origin["week"] = "2024-S10"
    assert SeasonalMean(seasons=2)._point(origin, past, 1)[0] == 9.0


def test_lightgbm_learns_the_epidemic(observations):
    model = registry.create("forecasting", "lightgbm_quantile", n_estimators=60).fit(observations)
    forecast = model.predict(1)
    assert forecast[["q10", "q50", "q90"]].notna().all().all()
    with pytest.raises(InvalidParamsError):
        model.predict(1, quantiles=(0.05, 0.5, 0.95))  # quantiles non appris


def test_horizon_and_quantiles_are_checked(observations):
    model = Persistence().fit(observations)
    with pytest.raises(InvalidParamsError):
        model.predict(3)
    with pytest.raises(InvalidParamsError):
        parse_quantiles("0.1,0.9")  # pas de médiane
    with pytest.raises(InvalidParamsError):
        parse_quantiles("0,0.5")
    with pytest.raises(DataValidationError):
        Persistence().predict(1)  # pas entraîné


@pytest.mark.parametrize(
    ("key", "params"),
    [("persistence", {}), ("seasonal_mean", {}), ("lightgbm_quantile", {"n_estimators": 60})],
)
def test_backtest_gives_metrics_per_horizon(observations, key, params):
    result = backtest(key, observations, "2023-2024", params=params)
    assert result["trained_until"] == "2023-S39"
    assert result["weeks"] == 28  # semaines 40 à 15 présentes dans les données
    for horizon in (1, 2):
        metric = result["metrics"][horizon]
        assert metric["n"] > 0
        assert np.isfinite(metric["mae"])
        assert 0 <= metric["coverage"] <= 1


def test_backtest_uses_no_future_data(observations):
    """Changer les semaines futures ne change pas une prévision faite avant elles."""
    changed = observations.copy()
    future = changed["week"].map(calendar.monday) > calendar.monday("2024-S05")
    changed.loc[future, "value"] *= 10

    first = backtest("persistence", observations, "2023-2024")["predictions"]
    second = backtest("persistence", changed, "2023-2024")["predictions"]
    early = ["region_code", "age_group", "horizon", "q10", "q50", "q90"]
    a = first[first["week"] == "2023-S45"][early].reset_index(drop=True)
    b = second[second["week"] == "2023-S45"][early].reset_index(drop=True)
    pd.testing.assert_frame_equal(a, b)


def test_backtest_needs_training_data(observations):
    with pytest.raises(DataValidationError):
        backtest("persistence", observations, "2017-2018")
