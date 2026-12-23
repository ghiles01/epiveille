"""Filtres d'exploration sur les extraits Odissé, Sentinelles et les imports libres."""

from pathlib import Path

import pandas as pd
import pytest

from epiveille_ml.core.errors import DataValidationError
from epiveille_ml.data.loader import read_table
from epiveille_ml.exploration.charts import chart_data
from epiveille_ml.exploration.filtering import apply_filters

DATA = Path(__file__).parent / "data"
PASSAGES = "taux_passages_grippe_sau"


def test_odisse_map():
    """Une semaine et une classe d'âge donnent une valeur par région, sans agrégation."""
    df = read_table(str(DATA / "odisse_extrait.csv"))
    result = apply_filters(
        df,
        [
            {"column": "semaine", "operator": "in", "values": ["2026-S47"]},
            {"column": "sursaud_cl_age_gene", "operator": "equals", "value": "Tous âges"},
        ],
    )
    assert chart_data(result, "map", "region", PASSAGES)["data"] == [
        {"regionCode": "01", "value": 217.50951604},
        {"regionCode": "84", "value": 820.5},
    ]
    assert result["taux_actes_grippe_sos"].isna().sum() == 1


def test_odisse_series():
    """Le code texte sélectionne la région sans perdre les semaines de la série."""
    df = read_table(str(DATA / "odisse_extrait.csv"))
    rules = [
        {"column": "region", "operator": "equals", "value": "84"},
        {"column": "sursaud_cl_age_gene", "operator": "in", "values": ["Tous âges"]},
    ]
    result = apply_filters(df, rules)
    pd.testing.assert_frame_equal(result, apply_filters(df, rules[::-1]))
    assert chart_data(result, "timeseries", "semaine", PASSAGES)["data"] == [
        {"x": "2026-S46", "y": 640.0},
        {"x": "2026-S47", "y": 820.5},
    ]


def test_sentinelles():
    """Combine deux intervalles inclusifs sur les semaines et les incidences brutes."""
    df = pd.read_csv(DATA / "sentinelles_extrait.csv", comment="#", encoding="iso-8859-1")
    result = apply_filters(
        df,
        [
            {"column": "week", "operator": "between", "min": 202552, "max": 202601},
            {"column": "inc100", "operator": "between", "min": 650},
        ],
    )
    assert result["inc100"].tolist() == [650, 762]


@pytest.mark.parametrize("rules", [[], [{"column": "n", "operator": "between", "max": 3}]])
def test_preserves_input(rules):
    """Le résultat est indépendant, même sans filtre et avec des index répétés."""
    df = pd.DataFrame({"n": [3, 1, 4], "code": ["01", "02", "03"]}, index=[7, 2, 7])
    original = df.copy()
    result = apply_filters(df, rules)
    pd.testing.assert_frame_equal(result, df.iloc[:2] if rules else df)
    result.iloc[0, 0] = 100
    pd.testing.assert_frame_equal(df, original)


def test_categories_and_codes():
    """Une sélection multiple accepte chaque valeur choisie et conserve les zéros initiaux."""
    df = pd.DataFrame({"code": ["01", "1", "02", None], "groupe": pd.Categorical(list("abba"))})
    result = apply_filters(
        df,
        [
            {"column": "groupe", "operator": "in", "values": ["a", "b"]},
            {"column": "code", "operator": "in", "values": ["01", "02"]},
        ],
    )
    pd.testing.assert_frame_equal(result, df.iloc[[0, 2]])


def test_literal_text():
    """La recherche ignore la casse, sans interpréter les expressions régulières."""
    df = pd.DataFrame({"nom": ["Été.1", "été21", None]})
    rule = {"column": "nom", "operator": "contains", "value": "ÉTÉ."}
    assert apply_filters(df, [rule]).index.tolist() == [0]
    rule["operator"] = "equals"
    pd.testing.assert_frame_equal(apply_filters(df, [rule]), df.iloc[:0])


@pytest.mark.parametrize("values", [[True, False, None], [" Oui ", "NON", None]])
def test_boolean(values):
    """Faux ne sélectionne ni les valeurs absentes ni les valeurs vraies."""
    df = pd.DataFrame({"flag": values})
    rule = {"column": "flag", "operator": "equals", "value": False}
    assert apply_filters(df, [rule]).index.tolist() == [1]


@pytest.mark.parametrize("native", [True, False])
def test_whole_day(native):
    """La borne supérieure inclut le dernier jour jusqu'à la fin de la journée."""
    dates = ["2026-01-01 23:59", "2026-01-02 00:00", None]
    df = pd.DataFrame({"jour": pd.to_datetime(dates) if native else dates})
    rule = {"column": "jour", "operator": "between", "min": "2026-01-01", "max": "2026-01-01"}
    assert apply_filters(df, [rule]).index.tolist() == [0]


def test_numeric_text_and_repeated_rules():
    """Deux critères sur la même colonne utilisent le type détecté sur le jeu entier."""
    df = pd.DataFrame({"n": ["2", "10", None, "20"]})
    rules = [
        {"column": "n", "operator": "between", "min": 3},
        {"column": "n", "operator": "between", "max": 10},
    ]
    pd.testing.assert_frame_equal(apply_filters(df, rules), df.iloc[[1]])


@pytest.mark.parametrize(
    "filters",
    [
        None,
        {},
        [None],
        [{}],
        [{"column": "absente", "operator": "equals", "value": "x"}],
        [{"column": "n", "operator": "contains", "value": "2"}],
        [{"column": "n", "operator": "between"}],
        [{"column": "n", "operator": "between", "min": 5, "max": 2}],
        [{"column": "n", "operator": "between", "min": True}],
        [{"column": "n", "operator": "between", "max": float("inf")}],
        [{"column": "n", "operator": "between", "max": None}],
        [{"column": "n", "operator": "between", "min": 1, "extra": 0}],
        [{"column": "jour", "operator": "between", "min": "2026-02-29"}],
        [{"column": "jour", "operator": "between", "max": "01/01/2026"}],
        [{"column": "flag", "operator": "equals", "value": 1}],
        [{"column": "code", "operator": "in", "values": []}],
        [{"column": "code", "operator": "in", "values": [1]}],
        [{"column": "code", "operator": "contains", "value": " "}],
        [{"column": "code", "operator": "inconnu"}],
    ],
)
def test_invalid_filters(filters):
    """Les critères invalides déclenchent une erreur métier exploitable par l'API."""
    df = pd.DataFrame({"n": [1], "jour": ["2026-01-01"], "flag": [True], "code": ["01"]})
    with pytest.raises(DataValidationError):
        apply_filters(df, filters)
