"""Vérifie les profils de tableaux importés et des extraits épidémiologiques locaux."""

import json
from datetime import date
from pathlib import Path

import pandas as pd

from epiveille_ml.data.connectors import sentinelles
from epiveille_ml.data.loader import read_table
from epiveille_ml.exploration.profiling import profile_dataset

DATA = Path(__file__).parent / "data"


def test_odisse_missing_percentages():
    """Vérifie l'arrondi à trois décimales sur le tableau entier et sur chaque taux."""
    df = read_table(str(DATA / "odisse_extrait.csv"))
    profile = profile_dataset(df)

    assert profile["rowCount"] == 13
    assert profile["columnCount"] == 8
    assert profile["missingCount"] == 7
    assert profile["missingPercentage"] == 6.731
    assert profile["duplicateRows"] == 0

    columns = {col["name"]: col for col in profile["columns"]}
    assert columns["date_complet"]["type"] == "date"
    assert columns["region"]["type"] == "text"
    assert columns["taux_hospit_grippe_sau"]["missingCount"] == 1
    assert columns["taux_hospit_grippe_sau"]["missingPercentage"] == 7.692
    assert columns["taux_actes_grippe_sos"]["missingCount"] == 6
    assert columns["taux_actes_grippe_sos"]["missingPercentage"] == 46.154


def test_sentinelles_complete_data():
    """Vérifie le profil après conversion de l'extrait Sentinelles au format commun."""
    content = (DATA / "sentinelles_extrait.csv").read_bytes()
    df = sentinelles.parse(content, as_of=date(2026, 12, 2))
    profile = profile_dataset(df)

    assert profile["rowCount"] == 8
    assert profile["columnCount"] == 5
    assert profile["missingCount"] == 0
    assert profile["missingPercentage"] == 0.0
    assert profile["duplicateRows"] == 0
    assert all(col["missingCount"] == 0 for col in profile["columns"])


def test_duplicate_rows_and_repeated_values():
    """Distingue les doublons de lignes des répétitions dans chaque colonne."""
    df = pd.DataFrame(
        {
            "Age": [25, 30, 25, None, 45],
            "Ville": ["Lyon", "Paris", "Lyon", "Lyon", None],
            "Temperature": [38.5, 39.2, 38.5, None, 37.5],
        }
    )
    profile = profile_dataset(df)

    assert profile["rowCount"] == 5
    assert profile["columnCount"] == 3
    assert profile["missingCount"] == 3
    assert profile["missingPercentage"] == 20.0
    assert profile["duplicateRows"] == 1
    columns = profile["columns"]
    assert [col["name"] for col in columns] == ["Age", "Ville", "Temperature"]
    assert [col["type"] for col in columns] == ["number", "category", "number"]
    assert [col["uniqueCount"] for col in columns] == [3, 2, 3]
    assert [col["duplicateCount"] for col in columns] == [1, 2, 1]
    assert all(col["missingCount"] == 1 for col in columns)
    assert all(col["missingPercentage"] == 20.0 for col in columns)


def test_empty_dataframe():
    """Renvoie un profil vide sans division par zéro."""
    assert profile_dataset(pd.DataFrame()) == {
        "rowCount": 0,
        "columnCount": 0,
        "missingCount": 0,
        "missingPercentage": 0.0,
        "duplicateRows": 0,
        "columns": [],
    }


def test_headers_without_rows():
    """Conserve les noms des colonnes même si le fichier ne contient que son en-tête."""
    profile = profile_dataset(pd.DataFrame(columns=["Age", "Ville"]))

    assert profile["rowCount"] == 0
    assert profile["columnCount"] == 2
    assert [col["name"] for col in profile["columns"]] == ["Age", "Ville"]
    assert all(col["missingPercentage"] == 0.0 for col in profile["columns"])


def test_all_missing_column():
    """Exclut les valeurs absentes des comptes de valeurs distinctes et répétées."""
    df = pd.DataFrame({"Age": [25, 30], "Vide": [None, None]})
    profile = profile_dataset(df)

    assert profile["missingPercentage"] == 50.0
    assert profile["columns"][1] == {
        "name": "Vide",
        "type": "text",
        "missingCount": 2,
        "missingPercentage": 100.0,
        "uniqueCount": 0,
        "duplicateCount": 0,
    }


def test_profile_preserves_input():
    """Vérifie que le calcul conserve les lignes, les types, les valeurs et l'index."""
    df = pd.DataFrame({"Code": ["01", "01", None], "Age": [25, 25, 30]}, index=[4, 2, 7])
    original = df.copy()

    profile_dataset(df)

    pd.testing.assert_frame_equal(df, original)


def test_profile_json_serialization():
    """Vérifie que le profil peut être transmis en JSON strict sans perdre les accents."""
    df = pd.DataFrame({"Prénom": ["André", None], "Température": [None, 38.5]})
    profile = profile_dataset(df)

    encoded = json.dumps(profile, ensure_ascii=False, allow_nan=False)

    assert "Température" in encoded
    assert json.loads(encoded) == profile
