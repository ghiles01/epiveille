"""Séparation chronologique par périodes distinctes sur les sources et les imports."""

from pathlib import Path

import pandas as pd
import pytest

from epiveille_ml.core.errors import DataValidationError
from epiveille_ml.data.loader import read_table
from epiveille_ml.preprocessing.splitting import split

DATA = Path(__file__).parent / "data"


def test_sentinelles_temporal_split():
    """Un quart des quatre semaines représente cinq des huit observations renseignées."""
    df = pd.read_csv(DATA / "sentinelles_extrait.csv", comment="#", encoding="iso-8859-1")
    df = df.dropna(subset=["inc100"])
    train, test = split(df, "inc100", "temporal", test_size=0.25, time_column="week")
    assert train["week"].tolist() == [202552, 202601, 202646]
    pd.testing.assert_frame_equal(test, df[df["week"] == 202647])
    assert len(test) == 5


def test_odisse_dates_and_weeks():
    """Les dates du lundi et les semaines ISO donnent la même coupure pour toutes les régions."""
    df = read_table(str(DATA / "odisse_extrait.csv"))
    original = df.copy()
    target = "taux_actes_grippe_sos"
    train, test = split(df, target, "temporal", time_column="semaine")
    train_dates, test_dates = split(df, target, "temporal", time_column="date_complet")
    pd.testing.assert_frame_equal(train, train_dates)
    pd.testing.assert_frame_equal(test, test_dates)
    pd.testing.assert_frame_equal(df, original)
    assert train["semaine"].tolist() == ["2026-S02", "2026-S46", "2026-S46"]
    assert test["semaine"].eq("2026-S47").all()
    assert len(train) + len(test) == len(df)
    assert test[target].isna().any()


def test_iso_year_transition_and_duplicate_index():
    """Garde la semaine 53 et l'ordre des observations d'une même semaine à index répétés."""
    df = pd.DataFrame(
        {
            "week": ["2021-S01", "2020-S53", "2021-S01", "2020-S52", "2021-S05"],
            "target_h1": [2, 1, 3, 0, None],
        },
        index=[4, 4, 2, 7, 4],
    )
    train, test = split(df, "target_h1", "temporal", test_size=0.3, time_column="week")
    pd.testing.assert_frame_equal(train, df.iloc[[3, 1]])
    pd.testing.assert_frame_equal(test, df.iloc[[0, 2, 4]])


def test_datetimes_in_same_day():
    """Les heures d'une même journée appartiennent à la même période."""
    dates = pd.to_datetime(["2026-01-03 15:00", "2026-01-01 09:00", "2026-01-03 08:00"])
    df = pd.DataFrame({"jour": dates, "y": [2, 1, 3]})
    train, test = split(df, "y", "temporal", time_column="jour")
    assert train["y"].tolist() == [1]
    assert test["y"].tolist() == [2, 3]


@pytest.mark.parametrize("column", [None, "", "absente"])
def test_missing_time_column(column):
    """La séparation temporelle exige le nom d'une colonne présente."""
    df = pd.DataFrame({"y": [1, 2]})
    with pytest.raises(DataValidationError, match="colonne temporelle"):
        split(df, "y", "temporal", time_column=column)


@pytest.mark.parametrize(
    "values, message",
    [
        ([], "deux périodes"),
        ([202601, 202601], "deux périodes"),
        (["2026-S01", None], "manquantes"),
        (["2026-S01", "2026-S99"], "Semaine ISO"),
        ([202101, 202153], "Semaine ISO"),
        (["2026-01-01", "2026-02-30"], "Date invalide"),
        (["2026-01-01", "today"], "Date invalide"),
        ([1, 2], "Date invalide"),
    ],
)
def test_invalid_periods(values, message):
    """Signale une chronologie impossible à établir ou à séparer."""
    df = pd.DataFrame({"t": values, "y": range(len(values))})
    with pytest.raises(DataValidationError, match=message):
        split(df, "y", "temporal", time_column="t")


@pytest.mark.parametrize("size", [0, -0.5, 1, 2, float("nan"), "0.2", None, 0.9])
def test_invalid_test_size(size):
    """Refuse une fraction invalide ou qui laisserait l'entraînement vide après arrondi."""
    df = pd.DataFrame({"week": [202601, 202602], "y": [0, 1]})
    with pytest.raises(DataValidationError, match="test_size"):
        split(df, "y", "temporal", test_size=size, time_column="week")


@pytest.mark.parametrize("method", ["random", "stratified"])
def test_other_methods(method):
    """Les séparations existantes restent reproductibles sans colonne temporelle."""
    df = pd.DataFrame({"y": [0, 1] * 10})
    train, test = split(df, "y", method=method)
    assert len(train) == 16
    assert len(test) == 4
    assert train.index.intersection(test.index).empty
    pd.testing.assert_frame_equal(test, split(df, "y", method=method)[1])
