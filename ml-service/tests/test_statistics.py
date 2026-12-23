"""Statistiques descriptives sur les extraits Odissé et Sentinelles et des tableaux de contrôle."""

import json
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from epiveille_ml.data.connectors import sentinelles
from epiveille_ml.data.loader import read_table
from epiveille_ml.exploration.statistics import describe_columns


@pytest.fixture(scope="module")
def odisse_stats():
    """Calcule une fois les statistiques de l'extrait local Odissé."""
    path = Path(__file__).parent / "data" / "odisse_extrait.csv"
    return describe_columns(read_table(str(path)))


@pytest.fixture(scope="module")
def sentinelles_stats():
    """Utilise le connecteur Sentinelles pour exclure les commentaires et le taux absent."""
    path = Path(__file__).parent / "data" / "sentinelles_extrait.csv"
    df = sentinelles.parse(path.read_bytes(), as_of=date(2026, 12, 2))
    return describe_columns(df)


def test_sentinelles_incidence(sentinelles_stats):
    """Vérifie les statistiques des huit taux d'incidence renseignés."""
    assert sentinelles_stats["value"] == {
        "type": "number",
        "count": 8,
        "mean": 286.875,
        "median": 144.5,
        "q1": 116.5,
        "q3": 356.0,
        "min": 108.0,
        "max": 762.0,
        "std": 265.114,
    }


def test_sentinelles_week_frequencies(sentinelles_stats):
    """Vérifie que cinq des huit observations correspondent à la semaine 2026-S47."""
    weeks = sentinelles_stats["week"]
    assert weeks["type"] == "category"
    assert weeks["mode"] == ["2026-S47"]
    frequencies = weeks["frequencies"]
    assert {row["value"]: (row["count"], row["percentage"]) for row in frequencies} == {
        "2026-S47": (5, 62.5),
        "2026-S46": (1, 12.5),
        "2026-S01": (1, 12.5),
        "2025-S52": (1, 12.5),
    }


def test_odisse_numeric_statistics(odisse_stats):
    """Retrouve les statistiques des passages aux urgences arrondies à trois décimales."""
    assert odisse_stats["taux_passages_grippe_sau"] == {
        "type": "number",
        "count": 13,
        "mean": 943.913,
        "median": 242.131,
        "q1": 150.0,
        "q3": 820.5,
        "min": 0.0,
        "max": 6060.606,
        "std": 1670.075,
    }


def test_odisse_missing_rates(odisse_stats):
    """Compte uniquement les taux renseignés pour chaque indicateur."""
    assert odisse_stats["taux_hospit_grippe_sau"]["count"] == 12
    assert odisse_stats["taux_actes_grippe_sos"]["count"] == 7


def test_odisse_tied_modes(odisse_stats):
    """Conserve les deux régions ex æquo sans imposer leur ordre."""
    regions = odisse_stats["reglib"]
    assert regions["type"] == "category"
    assert regions["count"] == 13
    assert set(regions["mode"]) == {"Auvergne-Rhône-Alpes", "Guadeloupe"}
    frequencies = regions["frequencies"]
    actual = {row["value"]: (row["count"], row["percentage"]) for row in frequencies}
    assert actual == {
        "Guadeloupe": (3, 23.077),
        "Auvergne-Rhône-Alpes": (3, 23.077),
        "Martinique": (2, 15.385),
        "Île-de-France": (2, 15.385),
        "Guyane": (1, 7.692),
        "Mayotte": (1, 7.692),
        "Corse": (1, 7.692),
    }


def test_numeric_strings_and_missing_values():
    """Convertit les nombres textuels et exclut les absences de tous les calculs."""
    df = pd.DataFrame({"Mesure": ["1", None, "3", "5"]})
    assert describe_columns(df)["Mesure"] == {
        "type": "number",
        "count": 3,
        "mean": 3.0,
        "median": 3.0,
        "q1": 2.0,
        "q3": 4.0,
        "min": 1.0,
        "max": 5.0,
        "std": 2.0,
    }


def test_category_excludes_missing_and_unused_values():
    """Calcule les fréquences sur les valeurs présentes et ignore les catégories inutilisées."""
    cities = pd.Categorical(["Lyon", None, "Lyon", "Paris"], categories=["Lyon", "Paris", "Nice"])
    result = describe_columns(pd.DataFrame({"Ville": cities}))
    assert result["Ville"] == {
        "type": "category",
        "count": 3,
        "mode": ["Lyon"],
        "frequencies": [
            {"value": "Lyon", "count": 2, "percentage": 66.667},
            {"value": "Paris", "count": 1, "percentage": 33.333},
        ],
    }


def test_boolean_frequencies():
    """Décrit les booléens par leurs effectifs et leur mode."""
    df = pd.DataFrame({"Vacciné": [True, False, True, True]})
    assert describe_columns(df)["Vacciné"] == {
        "type": "boolean",
        "count": 4,
        "mode": ["True"],
        "frequencies": [
            {"value": "True", "count": 3, "percentage": 75.0},
            {"value": "False", "count": 1, "percentage": 25.0},
        ],
    }


def test_single_observation_json():
    """Sérialise l'écart-type indéfini en null pour une observation unique."""
    stats = describe_columns(pd.DataFrame({"Température": [38.5, None]}))
    assert stats["Température"]["count"] == 1
    assert stats["Température"]["mean"] == 38.5
    assert stats["Température"]["std"] is None
    assert json.loads(json.dumps(stats, allow_nan=False)) == stats


def test_empty_dataframe():
    """Renvoie un dictionnaire vide en l'absence de colonnes."""
    assert describe_columns(pd.DataFrame()) == {}


def test_unsupported_columns_are_skipped():
    """Ignore les dates, le texte libre, les identifiants et les colonnes entièrement vides."""
    df = pd.DataFrame(
        {
            "Date": pd.to_datetime(["2026-01-01", "2026-01-02"]),
            "Note": ["Toux persistante", "Aucun symptôme"],
            "Code": ["001", "002"],
            "Vide": [None, None],
            "Age": [25, 30],
        }
    )
    assert set(describe_columns(df)) == {"Age"}


def test_preserves_input():
    """Préserve les types, les valeurs manquantes et l'index du tableau initial."""
    data = {"Age": ["25", None, "30"], "Ville": ["Lyon", "Lyon", "Paris"]}
    df = pd.DataFrame(data, index=[3, 1, 2])
    original = df.copy()
    describe_columns(df)
    pd.testing.assert_frame_equal(df, original)


@pytest.mark.parametrize("dtype", ["Int64", "Float64"])
def test_nullable_single_observation(dtype):
    """Convertit l'écart-type pd.NA en null pour les types numériques nullables."""
    df = pd.DataFrame({"Age": pd.Series([25, pd.NA], dtype=dtype)})
    stats = describe_columns(df)["Age"]

    assert stats["count"] == 1
    assert stats["mean"] == 25.0
    assert stats["std"] is None
    assert json.loads(json.dumps(stats, allow_nan=False)) == stats


def test_constant_column():
    """Une série constante a un écart-type nul et des quartiles identiques."""
    stats = describe_columns(pd.DataFrame({"Mesure": [4, 4, 4]}))["Mesure"]

    assert stats["std"] == 0.0
    assert stats["q1"] == stats["median"] == stats["q3"] == 4.0


def test_negative_numbers_and_zero():
    """Inclut les valeurs négatives et le zéro dans les calculs."""
    stats = describe_columns(pd.DataFrame({"Variation": [-8, 0, 4]}))["Variation"]

    assert stats["count"] == 3
    assert stats["mean"] == -1.333
    assert stats["median"] == 0.0
    assert stats["q1"] == -4.0
    assert stats["q3"] == 2.0


def test_infinite_values():
    """Les infinis sont exclus des calculs et du décompte des observations utilisables."""
    df = pd.DataFrame({"Mesure": [float("-inf"), 1.0, 3.0, float("inf")]})
    stats = describe_columns(df)["Mesure"]

    assert stats["count"] == 2
    assert stats["min"] == 1.0
    assert stats["max"] == 3.0
    assert stats["mean"] == 2.0
    assert json.loads(json.dumps(stats, allow_nan=False)) == stats


def test_no_finite_values():
    """Ignore une colonne sans aucune mesure finie."""
    df = pd.DataFrame({"Mesure": [float("-inf"), float("inf")]})
    assert describe_columns(df) == {}


def test_text_boolean_frequencies():
    """Regroupe les variantes textuelles pour le mode et les fréquences sans modifier la source."""
    df = pd.DataFrame({"Accord": ["oui", " Oui ", "YES", "True", " NON ", "no", "false", None]})
    original = df.copy()
    stats = describe_columns(df)["Accord"]

    assert stats["type"] == "boolean"
    assert stats["count"] == 7
    assert stats["mode"] == ["True"]
    assert stats["frequencies"] == [
        {"value": "True", "count": 4, "percentage": 57.143},
        {"value": "False", "count": 3, "percentage": 42.857},
    ]
    pd.testing.assert_frame_equal(df, original)


def test_headers_without_rows():
    """Un fichier avec uniquement un en-tête ne produit aucune statistique."""
    assert describe_columns(pd.DataFrame(columns=["Age", "Ville"])) == {}


def test_complete_json_result(odisse_stats, sentinelles_stats):
    """Vérifie la sérialisation JSON stricte des deux résultats complets."""
    results = {"odisse": odisse_stats, "sentinelles": sentinelles_stats}
    encoded = json.dumps(results, ensure_ascii=False, allow_nan=False)
    assert "Île-de-France" in encoded
    assert json.loads(encoded) == results
