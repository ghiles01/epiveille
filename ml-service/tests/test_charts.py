"""Données des six graphiques sur les extraits Odissé, Sentinelles et des cas limites."""

import json
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from epiveille_ml.core.errors import DataValidationError
from epiveille_ml.data.connectors import sentinelles
from epiveille_ml.data.loader import read_table
from epiveille_ml.exploration.charts import CHART_KINDS, chart_data

DATA = Path(__file__).parent / "data"
PASSAGES = "taux_passages_grippe_sau"
HOSPITALISATIONS = "taux_hospit_grippe_sau"


@pytest.fixture(scope="module")
def odisse_df():
    """Charge les taux et codes régionaux du CSV Odissé sans accès réseau."""
    return read_table(str(DATA / "odisse_extrait.csv"))


@pytest.fixture(scope="module")
def sentinelles_df():
    """Convertit l'extrait Sentinelles au format commun à une date fixe."""
    raw = (DATA / "sentinelles_extrait.csv").read_bytes()
    return sentinelles.parse(raw, as_of=date(2026, 12, 2))


def test_histogram_intervals(odisse_df):
    """Vérifie les bornes et les effectifs sans imposer le nombre de classes de NumPy."""
    bins = chart_data(odisse_df, "histogram", PASSAGES)["data"]
    values = odisse_df[PASSAGES]
    assert bins[0]["lower"] == values.min()
    assert bins[-1]["upper"] == values.max()
    assert sum(item["count"] for item in bins) == 13
    for i, item in enumerate(bins):
        assert item["lower"] < item["upper"]
        if i:
            assert item["lower"] == bins[i - 1]["upper"]
        inclusive = "both" if i == len(bins) - 1 else "left"
        inside = values.between(item["lower"], item["upper"], inclusive=inclusive)
        assert item["count"] == inside.sum()


def test_histogram_constant_and_nonfinite_values():
    """Une série constante conserve ses observations finies et exclut les autres."""
    df = pd.DataFrame({"x": [4, 4, None, np.inf, -np.inf]})
    bins = chart_data(df, "histogram", "x")["data"]
    assert sum(item["count"] for item in bins) == 2
    assert bins[0]["lower"] <= 4 <= bins[-1]["upper"]


def test_boxplot_odisse(odisse_df):
    """Retrouve les quartiles, les moustaches et les deux valeurs extrêmes de l'extrait."""
    box = chart_data(odisse_df, "boxplot", PASSAGES)["data"]
    assert box["q1"] == 150.0
    assert box["median"] == pytest.approx(242.13075061)
    assert box["q3"] == 820.5
    assert box["iqr"] == 670.5
    assert box["lowerWhisker"] == 0.0
    assert box["upperWhisker"] == pytest.approx(1015.0812065)
    assert sorted(box["outliers"]) == pytest.approx([2400.0, 6060.6060606])


def test_boxplot_single_value():
    """Une observation unique donne deux moustaches identiques et aucun point extrême."""
    box = chart_data(pd.DataFrame({"x": [None, 5]}), "boxplot", "x")["data"]
    assert box["lowerWhisker"] == box["upperWhisker"] == 5
    assert box["iqr"] == 0
    assert box["outliers"] == []


def test_scatter_odisse(odisse_df):
    """Exclut la ligne incomplète et conserve les deux observations à l'origine."""
    points = chart_data(odisse_df, "scatter", PASSAGES, HOSPITALISATIONS)["data"]
    assert len(points) == 12
    assert points.count({"x": 0.0, "y": 0.0}) == 2
    assert all(point["x"] != 150 for point in points)


def test_scatter_keeps_pairs():
    """Filtre les deux axes ensemble sans décaler les coordonnées."""
    df = pd.DataFrame({"x": [1, None, "3", np.inf, 5], "y": [None, 2, "4", 8, -np.inf]})
    assert chart_data(df, "scatter", "x", "y")["data"] == [{"x": 3.0, "y": 4.0}]


def test_bar_odisse(odisse_df):
    """Vérifie les sept régions et la part de la Guadeloupe arrondie à trois décimales."""
    bars = chart_data(odisse_df, "bar", "reglib")["data"]
    assert len(bars) == 7
    assert sum(bar["count"] for bar in bars) == 13
    assert {"label": "Guadeloupe", "count": 3, "percentage": 23.077} in bars


def test_bar_ignores_missing_and_unused_categories():
    """Calcule les parts sur les seules modalités observées."""
    df = pd.DataFrame({"x": pd.Categorical(["A", None, "A"], categories=["A", "B"])})
    assert chart_data(df, "bar", "x")["data"] == [{"label": "A", "count": 2, "percentage": 100}]


def test_timeseries_sentinelles(sentinelles_df):
    """Trie les semaines à cheval sur deux années sans inventer les semaines absentes."""
    region = sentinelles_df[sentinelles_df["region_code"] == "84"].iloc[::-1]
    assert chart_data(region, "timeseries", "week", "value")["data"] == [
        {"x": "2025-S52", "y": 762.0},
        {"x": "2026-S01", "y": 650.0},
        {"x": "2026-S47", "y": 109.0},
    ]


def test_timeseries_raw_sentinelles():
    """Trie les semaines numériques brutes sans modifier les libellés de Sentinelles."""
    df = pd.read_csv(DATA / "sentinelles_extrait.csv", comment="#", encoding="iso-8859-1")
    region = df[df["geo_insee"] == 84]
    points = chart_data(region, "timeseries", "week", "inc100")["data"]
    assert [point["x"] for point in points] == ["202552", "202601", "202647"]


def test_timeseries_missing_numeric_week():
    """Ignore la ligne sans semaine et reconnaît la semaine 53 de 2020."""
    df = pd.DataFrame({"week": [202101, None, 202053], "value": [2, 9, 1]})
    points = chart_data(df, "timeseries", "week", "value")["data"]
    assert [point["y"] for point in points] == [1, 2]


@pytest.mark.parametrize("week", [202699, 202600, 202153, 202647.5, "202699", 47])
def test_timeseries_invalid_numeric_week(week):
    """Refuse les codes incorrects, y compris les années sans semaine 53."""
    df = pd.DataFrame({"week": [202601, week], "value": [1, 2]})
    with pytest.raises(DataValidationError, match="invalide"):
        chart_data(df, "timeseries", "week", "value")


def test_timeseries_dates():
    """Trie les dates réelles et conserve l'ordre des observations du même jour."""
    df = pd.DataFrame({"x": ["2026-10-01", "2026-2-01", "2026-2-01"], "y": [3, 2, 1]})
    points = chart_data(df, "timeseries", "x", "y")["data"]
    assert [point["y"] for point in points] == [2, 1, 3]


@pytest.mark.parametrize("date_value", ["2026-S99", "2026-02-30", "inconnue"])
def test_timeseries_invalid_date(date_value):
    """Signale une semaine ou une date impossible."""
    df = pd.DataFrame({"x": [date_value], "y": [1]})
    with pytest.raises(DataValidationError, match="invalide"):
        chart_data(df, "timeseries", "x", "y")


def test_map_sentinelles(sentinelles_df):
    """Associe chaque région observée à son incidence pour la semaine choisie."""
    week = sentinelles_df[sentinelles_df["week"] == "2026-S47"]
    points = chart_data(week, "map", "region_code", "value")["data"]
    assert len(points) == 5
    assert {point["regionCode"]: point["value"] for point in points} == {
        "27": 258,
        "44": 120,
        "53": 169,
        "75": 119,
        "84": 109,
    }


@pytest.mark.parametrize("codes", [[1.0, 84.0, None], [" 1.00 ", "84", None], ["01", "84", None]])
def test_map_normalizes_integer_codes(codes):
    """Accepte les codes entiers lus comme décimaux et ignore les codes absents."""
    df = pd.DataFrame({"code": codes, "value": [10, 0, 25]})
    assert chart_data(df, "map", "code", "value")["data"] == [
        {"regionCode": "01", "value": 10.0},
        {"regionCode": "84", "value": 0.0},
    ]


@pytest.mark.parametrize("code", ["", "  ", "ABC", "123", -1, 1.5])
def test_map_rejects_invalid_codes(code):
    """Refuse les codes vides ou mal formés avant l'ajout du zéro initial."""
    df = pd.DataFrame({"x": [code], "y": [10]})
    with pytest.raises(DataValidationError, match="codes régionaux"):
        chart_data(df, "map", "x", "y")


def test_map_duplicate_after_normalization():
    """Détecte deux écritures du même code régional."""
    df = pd.DataFrame({"x": ["01", "1.0"], "y": [10, 20]})
    with pytest.raises(DataValidationError, match="Plusieurs valeurs"):
        chart_data(df, "map", "x", "y")


@pytest.mark.parametrize(
    ("kind", "x", "y", "message"),
    [
        ("unknown", "x", None, "inconnu"),
        ("bar", "absente", None, "introuvable"),
        ("scatter", "x", "absente", "introuvable"),
        ("scatter", "x", "x", "différentes"),
        ("scatter", "x", None, "deuxième"),
        ("timeseries", "x", None, "deuxième"),
        ("map", "x", None, "deuxième"),
    ],
)
def test_invalid_parameters(kind, x, y, message):
    """Refuse un graphique inconnu, une colonne absente ou des axes incompatibles."""
    with pytest.raises(DataValidationError, match=message):
        chart_data(pd.DataFrame({"x": [1]}), kind, x, y)


def test_empty_table():
    """Refuse un tableau sans lignes."""
    with pytest.raises(DataValidationError, match="vide"):
        chart_data(pd.DataFrame(columns=["x"]), "bar", "x")


@pytest.mark.parametrize("kind", CHART_KINDS)
def test_no_usable_values(kind):
    """Signale que le graphique ne dispose d'aucune donnée exploitable."""
    df = pd.DataFrame({"x": [None], "y": [None]})
    y = "y" if kind in {"timeseries", "scatter", "map"} else None
    with pytest.raises(DataValidationError, match="Aucun"):
        chart_data(df, kind, "x", y)


@pytest.mark.parametrize("kind", CHART_KINDS)
def test_chart_json_and_input(kind):
    """Vérifie le contrat JSON et la conservation des données pour chaque graphique."""
    df = pd.DataFrame({"code": [1, 2, 3], "value": [1.5, 2.5, np.inf]})
    df["week"] = ["2026-S02", "2026-S01", "2026-S03"]
    original = df.copy()
    x = "week" if kind == "timeseries" else "code"
    y = "value" if kind in {"scatter", "timeseries", "map"} else None
    result = chart_data(df, kind, x, y)

    assert result["kind"] == kind
    assert result["x"] == x
    assert result["y"] == y
    assert result["data"]
    assert json.loads(json.dumps(result, allow_nan=False)) == result
    pd.testing.assert_frame_equal(df, original)


def test_histogram_sentinelles(sentinelles_df):
    """Couvre les huit taux sans dépendre du nombre de classes choisi par NumPy."""
    bins = chart_data(sentinelles_df, "histogram", "value")["data"]
    assert bins[0]["lower"] == 108
    assert bins[-1]["upper"] == 762
    assert sum(item["count"] for item in bins) == 8


def test_boxplot_sentinelles(sentinelles_df):
    """Distingue la moustache supérieure du pic d'incidence à 762."""
    box = chart_data(sentinelles_df, "boxplot", "value")["data"]
    assert box["q1"] == 116.5
    assert box["median"] == 144.5
    assert box["q3"] == 356
    assert box["upperWhisker"] == 650
    assert box["outliers"] == [762]


def test_scatter_sentinelles_raw():
    """Compare les deux mesures brutes et exclut la ligne sans incidence."""
    raw = pd.read_csv(DATA / "sentinelles_extrait.csv", comment="#", encoding="iso-8859-1")
    points = chart_data(raw, "scatter", "inc", "inc100")["data"]
    assert len(points) == 8
    assert {"x": 6805, "y": 120} in points
    assert {"x": 61000, "y": 762} in points


def test_bar_sentinelles(sentinelles_df):
    """Compte les observations par région en conservant les codes textuels."""
    bars = chart_data(sentinelles_df, "bar", "region_code")["data"]
    assert len(bars) == 5
    assert sum(bar["count"] for bar in bars) == 8
    assert {"label": "84", "count": 3, "percentage": 37.5} in bars


def test_timeseries_odisse(odisse_df):
    """Trie les semaines pour une région et une classe d'âge fixes."""
    all_ages = odisse_df["sursaud_cl_age_gene"] == "Tous âges"
    rows = odisse_df[(odisse_df["region"] == "84") & all_ages]
    assert chart_data(rows, "timeseries", "semaine", PASSAGES)["data"] == [
        {"x": "2026-S46", "y": 640.0},
        {"x": "2026-S47", "y": 820.5},
    ]


def test_map_odisse(odisse_df):
    """Conserve le zéro initial du code de la Guadeloupe dans l'export brut."""
    all_ages = odisse_df["sursaud_cl_age_gene"] == "Tous âges"
    mask = (odisse_df["semaine"] == "2026-S47") & all_ages
    points = chart_data(odisse_df[mask], "map", "region", PASSAGES)["data"]
    assert len(points) == 2
    assert {p["regionCode"]: p["value"] for p in points} == pytest.approx(
        {"01": 217.50951604, "84": 820.5}
    )
