"""Discrétisation des variables numériques et rejeu des seuils appris."""

from pathlib import Path

import pandas as pd
import pytest

from epiveille_ml.core import registry
from epiveille_ml.core.errors import DataValidationError, InvalidParamsError
from epiveille_ml.data.loader import read_table
from epiveille_ml.preprocessing.recipe import Recipe, RecipeStep

DATA = Path(__file__).parent / "data"


@pytest.mark.parametrize(
    "method, expected",
    [
        ("equal_width", ["bas"] * 7 + ["moyen", "élevé"]),
        ("equal_frequency", ["bas"] * 3 + ["moyen"] * 3 + ["élevé"] * 3),
    ],
)
def test_automatic_methods(method, expected):
    """Distingue les intervalles réguliers des groupes de fréquence comparable."""
    df = pd.DataFrame({"x": [0, 5, 10, 15, 20, 25, 30, 60, 90]})
    original = df.copy()
    step = registry.create("preprocessing", "discretize", method=method)
    result = step.fit(df).transform(df)
    assert result["x"].tolist() == expected
    assert result["x"].cat.ordered
    pd.testing.assert_frame_equal(df, original)


@pytest.mark.parametrize("method, upper", [("equal_width", 50), ("equal_frequency", 10)])
def test_training_thresholds(method, upper):
    """Applique les seuils appris même en dehors de la plage d'entraînement."""
    train = pd.DataFrame({"x": [0, 10, 100, None]})
    test = pd.DataFrame({"x": [-5, upper, upper + 1, 150, None]}, index=[9, 9, 5, 4, 2])
    step = registry.create(
        "preprocessing", "discretize", method=method, bins=2, labels="A,B", thresholds="999"
    )
    result = step.fit(train).transform(test)
    assert result["x"].iloc[:4].tolist() == ["A", "A", "B", "B"]
    assert pd.isna(result["x"].iloc[-1])
    assert result.index.equals(test.index)


def test_custom_intervals():
    """Déduit quatre classes des trois seuils et inclut la borne droite."""
    df = pd.DataFrame({"x": pd.array([-5, 0, 2, 3, 10, 11, None], dtype="Int64")})
    step = registry.create(
        "preprocessing",
        "discretize",
        method="custom",
        thresholds="0, 2.5, 10",
        labels="A, B, C, D",
    )
    result = step.fit(df).transform(df)
    assert result["x"].iloc[:-1].tolist() == ["A", "A", "B", "C", "C", "D"]
    assert pd.isna(result["x"].iloc[-1])


def test_default_selection():
    """Apprend des seuils distincts par variable et conserve les codes et booléens."""
    df = pd.DataFrame(
        {"a": [1, 2, 3], "b": [300, 200, 100], "code": ["01", "02", "03"], "ok": [True] * 3}
    )
    step = registry.create("preprocessing", "discretize")
    result = step.fit(df).transform(df)
    assert result["a"].tolist() == ["bas", "moyen", "élevé"]
    assert result["b"].tolist() == ["élevé", "moyen", "bas"]
    pd.testing.assert_frame_equal(result[["code", "ok"]], df[["code", "ok"]])


def test_refit():
    """Remplace les anciens seuils à chaque apprentissage."""
    step = registry.create("preprocessing", "discretize")
    test = pd.DataFrame({"x": [10]})
    with pytest.raises(RuntimeError, match="fit"):
        step.transform(test)
    assert step.fit(pd.DataFrame({"x": [0, 1, 2]})).transform(test)["x"].iat[0] == "élevé"
    assert step.fit(pd.DataFrame({"x": [0, 50, 100]})).transform(test)["x"].iat[0] == "bas"


@pytest.mark.parametrize("thresholds", ["", "a,2", "1,", "1,1", "2,1", "nan,2", "1,inf"])
def test_invalid_thresholds(thresholds):
    """Les seuils personnalisés doivent être finis et strictement croissants."""
    with pytest.raises(InvalidParamsError, match="seuils"):
        registry.create("preprocessing", "discretize", method="custom", thresholds=thresholds)


@pytest.mark.parametrize("labels", ["a,b", "a, ,c", "a,b,a"])
def test_invalid_labels(labels):
    """Exige un nom distinct et non vide par classe."""
    with pytest.raises(InvalidParamsError, match="classes"):
        registry.create("preprocessing", "discretize", labels=labels)


@pytest.mark.parametrize("values", [[1, 1], [float("nan")], [0, 0, 0, 0, 1]])
def test_unusable_quantiles(values):
    """Signale une colonne vide, constante ou des seuils intérieurs identiques."""
    step = registry.create("preprocessing", "discretize")
    with pytest.raises(DataValidationError, match="x"):
        step.fit(pd.DataFrame({"x": values}))


@pytest.mark.parametrize("data", [{"y": [1]}, {"x": ["Paris"]}, {"x": [float("inf")]}])
def test_invalid_column(data):
    """Contrôle les colonnes au moment du fit et du transform."""
    step = registry.create("preprocessing", "discretize", columns="x")
    with pytest.raises(DataValidationError, match="x"):
        step.fit(pd.DataFrame(data))
    step.fit(pd.DataFrame({"x": [0, 1, 2]}))
    with pytest.raises(DataValidationError, match="x"):
        step.transform(pd.DataFrame(data))


def test_odisse_ordinal_recipe():
    """L'encodage ordinal conserve l'ordre des classes sur les taux Odissé."""
    df = read_table(str(DATA / "odisse_extrait.csv"))
    name = "taux_passages_grippe_sau"
    params = {"method": "custom", "thresholds": "100,300", "columns": name}
    recipe = Recipe([RecipeStep("discretize", params), RecipeStep("ordinal", {"columns": name})])
    replay = Recipe.from_dict(recipe.to_dict())
    result = replay.fit(df).transform(df)
    assert result[name].iloc[:4].tolist() == [0, 1, 1, 2]
    pd.testing.assert_series_equal(result["region"], df["region"])


def test_sentinelles():
    """Découpe les incidences Sentinelles en préservant la semaine et la valeur absente."""
    df = pd.read_csv(DATA / "sentinelles_extrait.csv", comment="#", encoding="iso-8859-1")
    step = registry.create("preprocessing", "discretize", columns=" inc100, inc100 ")
    result = step.fit(df).transform(df)
    assert result["inc100"].value_counts(sort=False).tolist() == [3, 2, 3]
    pd.testing.assert_series_equal(result["inc100"].isna(), df["inc100"].isna())
    pd.testing.assert_series_equal(result["week"], df["week"])
