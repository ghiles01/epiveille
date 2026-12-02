"""Table de prévision (data/epidemic/forecast_table.py) et calendrier des saisons."""

from datetime import date

import pandas as pd
import pytest

from epiveille_ml.core.errors import DataValidationError
from epiveille_ml.data.epidemic import calendar
from epiveille_ml.data.epidemic.forecast_table import build_forecast_table


def observations(weeks, regions=("84", "11", "24"), indicators=("urgences_taux", "sos_taux")):
    """Valeurs faciles à reconnaître : région × 10 + position de la semaine dans la liste."""
    rows = []
    for i, week in enumerate(weeks):
        for region in regions:
            base = int(region) * 10 + i
            for indicator in indicators:
                rows.append((region, week, indicator, "tous", float(base)))
            rows.append((region, week, "sentinelles_inc100", "tous", float(base + 0.5)))
            rows.append((region, week, "urgences_taux", "65+", float(base * 2)))
    return pd.DataFrame(rows, columns=["region_code", "week", "indicator", "age_group", "value"])


WEEKS = ["2025-S50", "2025-S51", "2025-S52", "2026-S01", "2026-S02", "2026-S03"]


def test_one_row_per_region_week_and_age_group():
    table = build_forecast_table(observations(WEEKS), as_of=date(2026, 1, 25))
    assert len(table) == 6 * 3 * 2
    assert not table.duplicated(["region_code", "week", "age_group"]).any()


def test_lags_follow_the_calendar_across_the_new_year():
    table = build_forecast_table(observations(WEEKS), as_of=date(2026, 1, 25))
    row = table.query("region_code == '84' and week == '2026-S01' and age_group == 'tous'").iloc[0]
    assert row["urgences_taux"] == 843  # 84 × 10 + 3
    assert row["urgences_taux_lag1"] == 842  # 2025-S52
    assert row["urgences_taux_lag3"] == 840  # 2025-S50
    assert row["sentinelles_inc100"] == 843.5
    assert row["trend_2w"] == pytest.approx((843 - 841) / 841)


def test_targets_are_the_next_weeks():
    table = build_forecast_table(observations(WEEKS), as_of=date(2026, 1, 25))
    row = table.query("region_code == '84' and week == '2026-S01' and age_group == 'tous'").iloc[0]
    assert row["target_h1"] == 844
    assert row["target_h2"] == 845


def test_no_future_is_used():
    table = build_forecast_table(
        observations(WEEKS), as_of=date(2026, 1, 6)
    )  # mardi de la semaine 2
    assert table["week"].max() == "2026-S02"
    last = table[table["week"] == "2026-S02"]
    assert last["target_h1"].isna().all()  # S03 n'était pas encore connue
    before = table[table["week"] == "2026-S01"]
    assert before["target_h1"].notna().all()
    assert before["target_h2"].isna().all()


def test_missing_week_gives_empty_lag_not_a_wrong_value():
    weeks = ["2025-S50", "2025-S52", "2026-S01"]  # 2025-S51 manque
    table = build_forecast_table(observations(weeks), as_of=date(2026, 1, 25))
    row = table.query("region_code == '84' and week == '2025-S52' and age_group == 'tous'").iloc[0]
    assert pd.isna(row["urgences_taux_lag1"])
    assert row["urgences_taux_lag2"] == 840


def test_neighbors_mean():
    # Voisines de 84 (reference/regions.csv) présentes ici : 24 seulement.
    table = build_forecast_table(observations(WEEKS), as_of=date(2026, 1, 25))
    row = table.query("region_code == '84' and week == '2026-S01' and age_group == 'tous'").iloc[0]
    assert row["neighbors_mean"] == 243  # 24 × 10 + 3
    row = table.query("region_code == '11' and week == '2026-S01' and age_group == 'tous'").iloc[0]
    assert row["neighbors_mean"] == 243  # 24 est aussi voisine de 11


def test_sentinelles_is_shared_by_all_age_groups():
    table = build_forecast_table(observations(WEEKS), as_of=date(2026, 1, 25))
    rows = table.query("region_code == '84' and week == '2026-S01'")
    assert set(rows["age_group"]) == {"tous", "65+"}
    assert rows["sentinelles_inc100"].tolist() == [843.5, 843.5]
    assert rows["hospit_taux"].isna().all()  # indicateur absent : colonne vide, pas d'erreur


def test_calendar_columns():
    table = build_forecast_table(observations(WEEKS), as_of=date(2026, 1, 25))
    row = table.query("week == '2026-S01'").iloc[0]
    assert row["season"] == "2025-2026"
    assert row["week_of_season"] == 14  # S40 = 1 ; 2025 a 52 semaines
    assert row["in_season"]
    assert not row["atypical_season"]


def test_nothing_known_yet():
    with pytest.raises(DataValidationError, match="Aucune observation"):
        build_forecast_table(observations(WEEKS), as_of=date(2020, 1, 1))


@pytest.mark.parametrize(
    ("week", "expected"),
    [
        ("2026-S47", "2026-2027"),
        ("2027-S03", "2026-2027"),
        ("2026-S20", "2026-2027"),
        ("2021-S01", "2020-2021"),
    ],
)
def test_season(week, expected):
    assert calendar.season(week) == expected


def test_week_arithmetic_handles_53_week_years():
    assert calendar.shift("2020-S53", 1) == "2021-S01"
    assert calendar.shift("2021-S01", -1) == "2020-S53"
    assert calendar.week_of_season("2021-S01") == 15  # 2020 compte 53 semaines
