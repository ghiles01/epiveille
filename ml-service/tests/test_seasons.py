"""Profils et courbes de saisons (data/epidemic/season_profiles.py, season_curves.py)."""

from datetime import date

import pandas as pd
import pytest

from epiveille_ml.data.epidemic import calendar
from epiveille_ml.data.epidemic.season_curves import build_season_curves
from epiveille_ml.data.epidemic.season_profiles import build_season_profiles
from epiveille_ml.data.epidemic.season_series import is_complete, season_length

# Une saison en triangle : 10 en semaine 1, +10 par semaine jusqu'au pic (100) en semaine 10,
# puis -10 par semaine. Au-dessus de la mi-hauteur (50) : semaines 5 à 15.
SHAPE = [10 * i for i in range(1, 11)] + [100 - 10 * i for i in range(1, 10)] + [5] * 9


def season_weeks(start_year: int) -> list[str]:
    first = f"{start_year}-S40"
    return [calendar.shift(first, i) for i in range(28)]


def observations(start_year=2023, regions=("84", "11"), scale=None, ages=True):
    scale = scale or {"84": 1.0, "11": 2.0}
    rows = []
    for region in regions:
        for week, value in zip(season_weeks(start_year), SHAPE, strict=True):
            rows.append((region, week, "sentinelles_inc100", "tous", value * scale[region]))
            if ages:
                rows.append((region, week, "urgences_taux", "tous", 100.0))
                rows.append((region, week, "urgences_taux", "0-4", 300.0))
                rows.append((region, week, "urgences_taux", "65+", 50.0))
    return pd.DataFrame(rows, columns=["region_code", "week", "indicator", "age_group", "value"])


AFTER = date(2024, 6, 1)  # saison 2023-2024 terminée


def test_profile_of_a_triangle_season():
    profile = build_season_profiles(observations(), AFTER).set_index("region_code").loc["84"]
    assert profile["season"] == "2023-2024"
    assert profile["peak_week"] == 10 and profile["peak_value"] == 100
    assert profile["start_week"] == 5 and profile["end_week"] == 15
    assert profile["duration_weeks"] == 11
    assert profile["rise_weeks"] == 5 and profile["fall_weeks"] == 5
    assert profile["total"] == sum(SHAPE)
    assert profile["complete"] and not profile["atypical"]


def test_same_shape_different_intensity():
    profiles = build_season_profiles(observations(), AFTER).set_index("region_code")
    assert profiles.loc["11", "peak_value"] == 2 * profiles.loc["84", "peak_value"]
    assert profiles.loc["11", "duration_weeks"] == profiles.loc["84", "duration_weeks"]


def test_age_ratios():
    profile = build_season_profiles(observations(), AFTER).iloc[0]
    assert profile["ratio_0_4"] == pytest.approx(3.0)
    assert profile["ratio_65_plus"] == pytest.approx(0.5)


def test_age_ratios_are_empty_without_odisse():
    profiles = build_season_profiles(observations(ages=False), AFTER)
    assert profiles["ratio_0_4"].isna().all()


def test_current_season_is_not_complete():
    during = date(2024, 1, 20)  # semaine 3 de 2024 : en pleine saison
    profiles = build_season_profiles(observations(), during)
    assert not profiles["complete"].any()
    assert profiles["weeks_observed"].max() < 28


def test_curves_are_normalised_by_the_peak():
    curves = build_season_curves(observations(), AFTER).set_index("region_code")
    # Même forme, intensités différentes : mêmes courbes normalisées.
    assert curves.loc["84", "w10"] == 1.0
    assert curves.loc["84", "w01"] == pytest.approx(0.1)
    assert curves.loc["11", "w05"] == curves.loc["84", "w05"] == pytest.approx(0.5)
    assert curves.loc["11", "peak_value"] == 200
    assert pd.isna(curves.loc["84", "w29"])  # 2023 a 52 semaines


def test_53_week_seasons():
    assert season_length("2020-2021") == 29  # 2020 compte 53 semaines
    assert season_length("2023-2024") == 28


def test_complete_flag():
    assert is_complete("2023-2024", date(2024, 4, 20))  # semaine 16
    assert not is_complete("2023-2024", date(2024, 4, 10))  # semaine 15


def test_atypical_season_is_flagged():
    profiles = build_season_profiles(observations(start_year=2020), date(2021, 6, 1))
    assert profiles["atypical"].all()
