"""Corrélations sur les extraits Odissé et Sentinelles et les paires incomplètes."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from epiveille_ml.core.errors import DataValidationError
from epiveille_ml.data.loader import read_table
from epiveille_ml.exploration.correlations import correlation_matrix, target_correlations

pytestmark = pytest.mark.filterwarnings("error::RuntimeWarning")

DATA = Path(__file__).parent / "data"
PASSAGES = "taux_passages_grippe_sau"
HOSPITALISATIONS = "taux_hospit_grippe_sau"
SOS = "taux_actes_grippe_sos"


@pytest.fixture(scope="module")
def odisse_df():
    """Conserve les colonnes non numériques pour vérifier leur exclusion."""
    return read_table(str(DATA / "odisse_extrait.csv"))


@pytest.fixture(scope="module")
def sentinelles_df():
    """Compare les incidences brutes et les taux avant conversion au format commun."""
    return pd.read_csv(
        DATA / "sentinelles_extrait.csv",
        encoding="iso-8859-1",
        comment="#",
        usecols=["inc", "inc100"],
    )


@pytest.mark.parametrize(
    ("method", "expected"),
    [
        ("pearson", [[1, 0.951, 0.986], [0.951, 1, 0.821], [0.986, 0.821, 1]]),
        ("spearman", [[1, 0.656, 1], [0.656, 1, 0.571], [1, 0.571, 1]]),
    ],
)
def test_odisse_matrix(odisse_df, method, expected):
    """Vérifie les coefficients arrondis, la symétrie et les effectifs propres à chaque paire."""
    result = correlation_matrix(odisse_df, method)
    assert result["method"] == method
    assert result["columns"] == [PASSAGES, HOSPITALISATIONS, SOS]
    assert result["matrix"] == expected
    assert result["counts"] == [[13, 12, 7], [12, 12, 7], [7, 7, 7]]


def test_odisse_target(odisse_df):
    """Exclut la cible elle-même et les colonnes non numériques du résultat."""
    assert target_correlations(odisse_df, HOSPITALISATIONS) == {PASSAGES: 0.951, SOS: 0.821}


@pytest.mark.parametrize(("method", "expected"), [("pearson", 0.981), ("spearman", 0.5)])
def test_sentinelles_matrix(sentinelles_df, method, expected):
    """Vérifie les huit couples renseignés de l'extrait Sentinelles."""
    result = correlation_matrix(sentinelles_df, method)
    assert result["columns"] == ["inc", "inc100"]
    assert result["matrix"] == [[1, expected], [expected, 1]]
    assert result["counts"] == [[8, 8], [8, 8]]


def test_sentinelles_target(sentinelles_df):
    """Retrouve la corrélation de Pearson avec le taux pour 100 000 habitants."""
    assert target_correlations(sentinelles_df, "inc100") == {"inc": 0.981}


@pytest.mark.parametrize("method", ["pearson", "spearman"])
def test_perfect_correlations(method):
    """Vérifie les relations parfaitement croissantes et décroissantes."""
    df = pd.DataFrame({"x": [1, 2, 3], "y": [2, 4, 6], "z": [3, 2, 1]})
    result = correlation_matrix(df, method)
    assert result["matrix"] == [[1, 1, -1], [1, 1, -1], [-1, -1, 1]]


@pytest.mark.parametrize("method", ["pearson", "spearman"])
def test_undefined_correlations_are_json_null(method):
    """Conserve les effectifs même quand une corrélation est indéfinie."""
    df = pd.DataFrame({"x": [1, 2, 3], "constant": [4, 4, 4], "rare": [1, None, None]})
    result = correlation_matrix(df, method)
    assert result["counts"] == [[3, 3, 1], [3, 3, 1], [1, 1, 1]]
    assert result["matrix"] == [[1, None, None], [None, None, None], [None, None, None]]
    assert json.loads(json.dumps(result, allow_nan=False)) == result


def test_target_skips_undefined_pairs_without_warnings():
    """Écarte les variables constantes ou insuffisamment renseignées sans avertissement NumPy."""
    df = pd.DataFrame({"a": [1, 2, 3], "b": [4, 4, 4], "c": [1, None, None]})
    assert target_correlations(df, "a") == {}


def test_target_checks_variation_on_shared_rows():
    """Écarte les paires dont un axe devient constant après exclusion des valeurs absentes."""
    df = pd.DataFrame(
        {
            "target": [1, 1, 2, None],
            "constant_target": [4, 5, None, 7],
            "constant_feature": [4, 4, 4, 7],
            "positive": [1, 1, 2, 3],
            "negative": [9, 9, 8, 7],
        }
    )
    assert target_correlations(df, "target") == {"positive": 1.0, "negative": -1.0}


def test_infinities_and_missing_values():
    """Exclut les infinis des deux axes sans supprimer les observations des autres paires."""
    df = pd.DataFrame({"x": [1, 2, np.inf, 4, None], "y": [4, 2, 3, -np.inf, 5]})
    original = df.copy()
    result = correlation_matrix(df)
    assert result["method"] == "pearson"
    assert result["counts"] == [[3, 2], [2, 4]]
    assert result["matrix"] == [[1, -1], [-1, 1]]
    assert target_correlations(df, "x") == {"y": -1.0}
    pd.testing.assert_frame_equal(df, original)


def test_no_shared_rows():
    """Deux colonnes renseignées sur des lignes disjointes n'ont aucun couple valide."""
    df = pd.DataFrame({"x": [1, 2, None, None], "y": [None, None, 3, 4]})
    result = correlation_matrix(df)
    assert result["counts"] == [[2, 0], [0, 2]]
    assert result["matrix"] == [[1, None], [None, 1]]
    assert target_correlations(df, "x") == {}


def test_unknown_method(odisse_df):
    """Refuse une méthode absente du contrat de la fonction."""
    with pytest.raises(DataValidationError, match="Méthode de corrélation inconnue"):
        correlation_matrix(odisse_df, "kendall")


@pytest.mark.parametrize(
    ("df", "message"),
    [
        (pd.DataFrame(), "deux colonnes numériques"),
        (pd.DataFrame({"x": [1, 2], "ville": ["Lyon", "Paris"]}), "deux colonnes numériques"),
        (pd.DataFrame({"x": [1], "y": [2]}), "deux observations"),
    ],
    ids=["empty", "one-numeric-column", "one-row"],
)
def test_insufficient_matrix_data(df, message):
    """Signale une matrice impossible à construire faute de colonnes ou de lignes."""
    with pytest.raises(DataValidationError, match=message):
        correlation_matrix(df)


@pytest.mark.parametrize(
    ("data", "message"),
    [
        ({"x": [1, 2]}, "introuvable"),
        ({"x": [1, 2], "target": ["A", "B"]}, "cible doit être numérique"),
        ({"target": [1, 2]}, "deux colonnes numériques"),
        ({"x": [1, 2], "target": [5, 5]}, "deux valeurs distinctes"),
        ({"x": [1, 2], "target": [np.nan, np.inf]}, "deux valeurs distinctes"),
    ],
    ids=["missing", "text", "no-feature", "constant", "no-finite-value"],
)
def test_invalid_target(data, message):
    """Vérifie que la cible et les variables disponibles permettent le calcul."""
    with pytest.raises(DataValidationError, match=message):
        target_correlations(pd.DataFrame(data), "target")
