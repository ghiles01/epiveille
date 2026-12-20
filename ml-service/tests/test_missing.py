"""Traitement des valeurs manquantes sur des tableaux simples et les deux extraits réels."""

from pathlib import Path

import pandas as pd
import pytest

from epiveille_ml.core import registry
from epiveille_ml.core.errors import DataValidationError, InvalidParamsError
from epiveille_ml.data.loader import read_table
from epiveille_ml.preprocessing.recipe import Recipe, RecipeStep

DATA = Path(__file__).parent / "data"


@pytest.mark.parametrize("strategy, expected", [("mean", 24.5), ("median", 15.0)])
def test_training_statistics(strategy, expected):
    """Les valeurs du test ne doivent pas influencer la moyenne ou la médiane."""
    train = pd.DataFrame({"age": [10, 10, 20, 58], "ville": ["A"] * 4})
    test = pd.DataFrame({"age": pd.array([None, 100], dtype="Int64"), "ville": [None, "B"]})
    original = test.copy()
    step = registry.create("preprocessing", "impute", strategy=strategy)
    result = step.fit(train).transform(test)
    assert result["age"].tolist() == [expected, 100]
    pd.testing.assert_frame_equal(test, original)
    pd.testing.assert_series_equal(result["ville"], test["ville"])


def test_most_frequent():
    """Le mode s'apprend aussi sur le texte et les booléens."""
    train = pd.DataFrame({"ville": ["A", "A", "B"], "vaccin": [True, False, True]})
    test = pd.DataFrame({"ville": [None, "B"], "vaccin": [None, False]}, dtype="string")
    test["vaccin"] = pd.array([None, False], dtype="boolean")
    step = registry.create("preprocessing", "impute", strategy="most_frequent")
    result = step.fit(train).transform(test)
    assert result["ville"].tolist() == ["A", "B"]
    assert result["vaccin"].tolist() == [True, False]


def test_knn_uses_training_neighbors():
    """Les cinq voisins proches excluent le sixième point et les lignes du test."""
    train = pd.DataFrame({"x": [1, 2, 3, 4, 5, 100], "y": [2, 4, 6, 8, 10, 900]})
    test = pd.DataFrame({"x": [0, 0], "y": [None, 800]}, index=[9, 3])
    step = registry.create("preprocessing", "impute", strategy="knn")
    result = step.fit(train).transform(test)
    assert result["y"].tolist() == [6, 800]
    assert result.index.equals(test.index)
    assert pd.isna(test.loc[9, "y"])


def test_forward_fill():
    """Seules les valeurs précédentes du tableau fourni sont propagées."""
    df = pd.DataFrame({"x": [None, 2, None, 4]}, index=[5, 2, 1, 0])
    step = registry.create("preprocessing", "impute", strategy="ffill")
    result = step.fit(pd.DataFrame({"x": [99]})).transform(df)
    assert pd.isna(result.loc[5, "x"])
    assert result["x"].iloc[1:].tolist() == [2, 2, 4]
    assert result.index.equals(df.index)


def test_recipe_with_selected_columns():
    """La recette impute les colonnes choisies avant de supprimer les lignes incomplètes."""
    df = pd.DataFrame({"a": [1, None, 3], "b": [None, 5, 7], "c": [1, 2, None]})
    original = df.copy()
    steps = [RecipeStep("impute", {"columns": " a, b "}), RecipeStep("drop_missing_rows")]
    recipe = Recipe(steps)
    result = recipe.fit(df).transform(df)
    assert result.index.tolist() == [0, 1]
    assert result["a"].tolist() == [1, 2]
    assert result["b"].tolist() == [6, 5]
    pd.testing.assert_frame_equal(df, original)


def test_odisse():
    """La médiane par défaut comble les six trous du taux SOS sans toucher aux autres taux."""
    df = read_table(str(DATA / "odisse_extrait.csv"))
    column = "taux_actes_grippe_sos"
    step = registry.create("preprocessing", "impute", columns=column)
    result = step.fit(df).transform(df)
    missing = df[column].isna()
    assert missing.sum() == 6
    assert result.loc[missing, column].eq(df[column].median()).all()
    assert result["taux_hospit_grippe_sau"].isna().sum() == 1


def test_sentinelles():
    """La suppression ciblée garde les lignes dont seule une autre colonne est vide."""
    df = pd.read_csv(DATA / "sentinelles_extrait.csv", comment="#", encoding="iso-8859-1")
    df.loc[0, "inc"] = None
    step = registry.create("preprocessing", "drop_missing_rows", columns="inc100")
    result = step.fit(df).transform(df)
    assert len(result) == len(df) - 1
    assert result["inc100"].notna().all()
    assert pd.isna(result.loc[0, "inc"])


@pytest.mark.parametrize("key", ["impute", "drop_missing_rows"])
def test_unknown_column(key):
    """Une colonne absente produit une erreur métier explicite."""
    df = pd.DataFrame({"age": [25]})
    step = registry.create("preprocessing", key, columns="absente")
    with pytest.raises(DataValidationError, match="absente"):
        step.fit(df).transform(df)


@pytest.mark.parametrize("strategy", ["mean", "median", "knn"])
def test_numeric_strategy_on_text(strategy):
    """Une colonne texte explicitement sélectionnée ne peut pas être moyennée."""
    step = registry.create("preprocessing", "impute", strategy=strategy, columns="ville")
    with pytest.raises(DataValidationError, match="ville"):
        step.fit(pd.DataFrame({"ville": ["Lyon"]}))


@pytest.mark.parametrize("strategy", ["mean", "median", "most_frequent", "knn"])
def test_no_training_value(strategy):
    """Une colonne entièrement vide ne permet pas d'apprendre une valeur."""
    step = registry.create("preprocessing", "impute", strategy=strategy)
    with pytest.raises(DataValidationError, match="age"):
        step.fit(pd.DataFrame({"age": [float("nan")]}))


def test_invalid_strategy():
    """Le registre refuse les stratégies inconnues."""
    with pytest.raises(InvalidParamsError):
        registry.create("preprocessing", "impute", strategy="inconnue")


def test_fit_required_and_refit():
    """Un nouvel apprentissage remplace les colonnes et valeurs précédentes."""
    step = registry.create("preprocessing", "impute")
    df = pd.DataFrame({"x": [2, None]})
    with pytest.raises(RuntimeError, match="fit"):
        step.transform(df)
    step.fit(pd.DataFrame({"y": [12]}))
    with pytest.raises(DataValidationError, match="y"):
        step.transform(df)
    assert step.fit(df).transform(df)["x"].tolist() == [2, 2]
