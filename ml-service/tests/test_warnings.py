"""Avertissements sur les extraits Odissé et Sentinelles et les données utilisateur."""

import json
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from epiveille_ml.core.errors import DataValidationError
from epiveille_ml.data.connectors import sentinelles
from epiveille_ml.data.loader import read_table
from epiveille_ml.exploration.warnings import detect_warnings

DATA = Path(__file__).parent / "data"


def test_odisse_missing_rate():
    """Seul le taux SOS Médecins dépasse le seuil avec six absences sur treize."""
    df = read_table(str(DATA / "odisse_extrait.csv"))

    warnings = detect_warnings(df)

    assert len(warnings) == 1
    assert warnings[0]["type"] == "highMissing"
    assert warnings[0]["column"] == "taux_actes_grippe_sos"
    assert warnings[0]["percentage"] == 46.154


def test_sentinelles_constant_columns():
    """Le connecteur produit un seul indicateur et une seule classe d'âge."""
    raw = (DATA / "sentinelles_extrait.csv").read_bytes()
    df = sentinelles.parse(raw, as_of=date(2026, 12, 2))

    warnings = detect_warnings(df)

    assert len(warnings) == 2
    assert {(item["type"], item["column"]) for item in warnings} == {
        ("constant", "indicator"),
        ("constant", "age_group"),
    }


def test_uploaded_csv_all_warnings(tmp_path: Path):
    """Retrouve les quatre alertes du CSV utilisateur sans modifier les données importées."""
    path = tmp_path / "patients.csv"
    ages = [25, 30, 45, 50, 22, 38, 41, 60, 33, 29]
    pd.DataFrame(
        {
            "Age": ages,
            "Constante": 1,
            "Age_copie": ages,
            "Température": [38.5, None, None, 39.2, None, None, 37.5, None, None, None],
            "Grippe": ["Non"] * 9 + ["Oui"],
        }
    ).to_csv(path, sep=";", index=False, encoding="utf-8")
    df = read_table(str(path))
    original = df.copy()

    warnings = detect_warnings(df, target="Grippe")

    assert len(warnings) == 4
    alerts = {item["type"]: item for item in warnings}
    assert alerts["constant"]["column"] == "Constante"
    assert alerts["duplicate"]["column"] == "Age_copie"
    assert alerts["duplicate"]["duplicateOf"] == "Age"
    assert alerts["highMissing"]["column"] == "Température"
    assert alerts["highMissing"]["percentage"] == 70.0
    assert alerts["classImbalance"]["column"] == "Grippe"
    assert alerts["classImbalance"]["majorityClass"] == "Non"
    assert alerts["classImbalance"]["percentage"] == 90.0
    assert all(item["message"].strip() for item in warnings)
    assert json.loads(json.dumps(warnings, ensure_ascii=False, allow_nan=False)) == warnings
    pd.testing.assert_frame_equal(df, original)


@pytest.mark.parametrize("missing", [29, 30, 31, 100])
def test_missing_threshold(missing):
    """Le seuil de 30 % est inclus et une colonne entièrement vide n'est pas constante."""
    df = pd.DataFrame({"Mesure": [None] * missing + list(range(100 - missing))})

    warnings = detect_warnings(df)

    if missing < 30:
        assert warnings == []
    else:
        assert len(warnings) == 1
        assert warnings[0]["type"] == "highMissing"
        assert warnings[0]["percentage"] == missing


@pytest.mark.parametrize("majority", [50, 79, 80, 81])
def test_imbalance_threshold(majority):
    """Le seuil de 80 % porte sur les classes renseignées, même si la cible contient des trous."""
    labels = [1] * majority + [0] * (100 - majority) + [pd.NA]
    df = pd.DataFrame({"Classe": pd.Series(labels, dtype="Int64")})

    warnings = detect_warnings(df, target="Classe")

    if majority < 80:
        assert warnings == []
    else:
        assert len(warnings) == 1
        assert warnings[0]["type"] == "classImbalance"
        assert warnings[0]["majorityClass"] == "1"
        assert warnings[0]["percentage"] == majority


def test_no_imbalance_without_target():
    """Une colonne très déséquilibrée ne déclenche pas d'alerte de classe sans cible."""
    df = pd.DataFrame({"Grippe": ["Non"] * 9 + ["Oui"]})
    assert detect_warnings(df) == []


def test_constant_target():
    """Une classe unique est signalée comme constante sans alerte de déséquilibre."""
    df = pd.DataFrame({"Classe": ["A", "A", "A", "A", None]})
    warnings = detect_warnings(df, target="Classe")
    assert [item["type"] for item in warnings] == ["constant"]


def test_duplicate_columns_with_missing_values():
    """Chaque copie renvoie à la première colonne, y compris avec des absences identiques."""
    values = [10, 20, None, 40]
    df = pd.DataFrame({"A": values, "B": values, "C": values, "D": [10, None, 20, 40]})

    warnings = detect_warnings(df)

    assert len(warnings) == 2
    assert {(item["column"], item["duplicateOf"]) for item in warnings} == {
        ("B", "A"),
        ("C", "A"),
    }


def test_unknown_target():
    """Refuse une cible absente du tableau."""
    with pytest.raises(DataValidationError, match="Colonne cible introuvable : Grippe"):
        detect_warnings(pd.DataFrame({"Age": [25, 30]}), target="Grippe")


def test_empty_table():
    """Un tableau sans observations ne produit aucun avertissement."""
    assert detect_warnings(pd.DataFrame(columns=["Age", "Ville"])) == []
