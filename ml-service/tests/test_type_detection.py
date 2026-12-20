"""Tests de détection des types de colonnes pour l'atelier."""

from datetime import date
from pathlib import Path

import pandas as pd

from epiveille_ml.data.connectors.sentinelles import parse
from epiveille_ml.data.loader import read_table
from epiveille_ml.data.type_detection import detect_types

DATA = Path(__file__).parent / "data"


def test_native_types():
    """Reconnaît les types pandas et ignore les valeurs manquantes sans modifier le tableau."""
    df = pd.DataFrame(
        {
            "Age": [25, None],
            "Vacciné": pd.Series([True, None], dtype="boolean"),
            "Date": pd.to_datetime(["2025-01-15", None]),
            "Ville": pd.Categorical(["Lyon", "Paris"]),
            "Vide": [None, None],
        }
    )
    original = df.copy()

    assert detect_types(df) == {
        "Age": "number",
        "Vacciné": "boolean",
        "Date": "date",
        "Ville": "category",
        "Vide": "text",
    }
    pd.testing.assert_frame_equal(df, original)


def test_text_values():
    """Distingue les types représentés par des chaînes et conserve les codes en texte."""
    df = pd.DataFrame(
        {
            "Code": ["001", "002", "003"],
            "Actif": [" Oui ", "NON", None],
            "Mesure": ["1.5", "2", None],
            "Ville": ["Lyon", "Paris", "Lyon"],
            "Note": ["Toux persistante", "Fièvre depuis hier", "Aucun symptôme"],
        }
    )

    assert detect_types(df) == {
        "Code": "text",
        "Actif": "boolean",
        "Mesure": "number",
        "Ville": "category",
        "Note": "text",
    }


def test_odisse_csv_types():
    """Détecte les dates, les codes régionaux et les taux après lecture du CSV Odissé."""
    types = detect_types(read_table(str(DATA / "odisse_extrait.csv")))

    assert types["date_complet"] == "date"
    assert types["region"] == "text"
    assert types["taux_actes_grippe_sos"] == "number"


def test_sentinelles_types():
    """Vérifie les types après traitement des commentaires par le connecteur Sentinelles."""
    content = (DATA / "sentinelles_extrait.csv").read_bytes()
    types = detect_types(parse(content, as_of=date(2026, 11, 29)))

    assert types["value"] == "number"
    assert types["indicator"] == "category"
