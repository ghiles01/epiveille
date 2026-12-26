"""Nettoyage des tableaux et enchaînement des étapes dans une recette."""

from pathlib import Path

import pandas as pd
import pytest

from epiveille_ml.core import registry
from epiveille_ml.core.errors import DataValidationError, InvalidParamsError
from epiveille_ml.data.loader import read_table
from epiveille_ml.preprocessing.recipe import Recipe, RecipeStep

DATA = Path(__file__).parent / "data"


def test_drop_duplicates():
    """Conserve la première ligne identique, même en présence de valeurs manquantes."""
    df = pd.DataFrame({"a": [1, 1, 1], "b": [None, 2, None]}, index=[7, 3, 5])
    original = df.copy()
    step = registry.create("preprocessing", "drop_duplicates")
    result = step.fit(df).transform(df)
    pd.testing.assert_frame_equal(result, original.iloc[:2])
    pd.testing.assert_frame_equal(df, original)


def test_drop_columns():
    """Accepte les espaces et les noms répétés sans changer l'ordre des colonnes restantes."""
    df = pd.DataFrame({"a": [1], "b": [2], "c": [3], "d": [4]})
    step = registry.create("preprocessing", "drop_columns", columns=" b, d, b ")
    pd.testing.assert_frame_equal(step.transform(df), df[["a", "c"]])
    assert list(df.columns) == ["a", "b", "c", "d"]


def test_drop_all_columns():
    """Le champ vide désigne toutes les colonnes et conserve l'index."""
    df = pd.DataFrame({"age": [20, 35]}, index=[2, 8])
    step = registry.create("preprocessing", "drop_columns")
    pd.testing.assert_frame_equal(step.transform(df), df.iloc[:, :0])


def test_invalid_column_list():
    """Une liste de séparateurs seuls ne doit pas supprimer toutes les colonnes."""
    with pytest.raises(InvalidParamsError):
        registry.create("preprocessing", "drop_columns", columns=", ,")


def test_swap_names():
    """Deux noms peuvent être échangés sans déplacer les valeurs."""
    df = pd.DataFrame({"a": [1], "b": [2]})
    step = registry.create("preprocessing", "rename_columns", mapping=" a : b, b : a ")
    pd.testing.assert_frame_equal(step.transform(df), pd.DataFrame({"b": [1], "a": [2]}))
    assert list(df.columns) == ["a", "b"]


@pytest.mark.parametrize("mapping", ["", "a", "a:", ":b", "a:b:c", "a:b,a:c", "a:b,"])
def test_invalid_mapping(mapping):
    """Refuse une correspondance vide, ambiguë ou incomplète."""
    with pytest.raises(InvalidParamsError):
        registry.create("preprocessing", "rename_columns", mapping=mapping)


@pytest.mark.parametrize("mapping", ["a:b", "a:c,b:c"])
def test_duplicate_names(mapping):
    """Refuse les collisions avec une colonne conservée ou une autre colonne renommée."""
    step = registry.create("preprocessing", "rename_columns", mapping=mapping)
    with pytest.raises(DataValidationError, match="double"):
        step.transform(pd.DataFrame({"a": [1], "b": [2]}))


@pytest.mark.parametrize(
    "key, params",
    [("drop_columns", {"columns": "absente"}), ("rename_columns", {"mapping": "absente:b"})],
)
def test_unknown_column(key, params):
    """Signale le nom de la colonne absente lors de la transformation."""
    step = registry.create("preprocessing", key, **params)
    with pytest.raises(DataValidationError, match="absente"):
        step.transform(pd.DataFrame({"a": [1]}))


def test_odisse_recipe():
    """Renomme puis retire une colonne Odissé sans perdre les zéros des codes régionaux."""
    df = read_table(str(DATA / "odisse_extrait.csv"))
    original = df.copy()
    recipe = Recipe(
        [
            RecipeStep("rename_columns", {"mapping": "region:code,reglib:nom"}),
            RecipeStep("drop_columns", {"columns": "nom"}),
        ]
    )
    result = recipe.fit(df).transform(df)
    assert "nom" not in result.columns
    assert result["code"].tolist() == original["region"].tolist()
    assert "01" in result["code"].values
    pd.testing.assert_frame_equal(df, original)


def test_sentinelles_recipe():
    """Retirer une colonne peut rendre deux observations Sentinelles identiques."""
    df = pd.read_csv(DATA / "sentinelles_extrait.csv", comment="#", encoding="iso-8859-1")
    extra = df.iloc[[-1]].assign(geo_name="Autre libellé")
    combined = pd.concat([df, extra], ignore_index=True)
    recipe = Recipe(
        [RecipeStep("drop_columns", {"columns": "geo_name"}), RecipeStep("drop_duplicates")]
    )
    result = recipe.fit(combined).transform(combined)
    pd.testing.assert_frame_equal(result, df.drop(columns="geo_name"))
