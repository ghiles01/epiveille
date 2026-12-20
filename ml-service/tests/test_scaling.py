"""Mise à l'échelle sur des tableaux simples et les extraits Odissé et Sentinelles."""

from pathlib import Path

import pandas as pd
import pytest

from epiveille_ml.core import registry
from epiveille_ml.core.errors import DataValidationError, InvalidParamsError
from epiveille_ml.data.loader import read_table
from epiveille_ml.preprocessing.recipe import Recipe, RecipeStep

DATA = Path(__file__).parent / "data"
METHODS = ["standard", "minmax", "robust"]


@pytest.mark.parametrize(
    "method, train_values, expected",
    [
        ("standard", [10, 20], [0, 3]),
        ("minmax", [10, 20], [0.5, 2]),
        ("robust", [0, 2, 4, 6, 100], [2.75, 6.5]),
    ],
)
def test_training_scale(method, train_values, expected):
    """Les paramètres proviennent de l'entraînement, même pour des valeurs hors intervalle."""
    train = pd.DataFrame({"x": train_values})
    test = pd.DataFrame({"x": [15, 30]}, index=[9, 3])
    original = test.copy()
    step = registry.create("preprocessing", "scale", method=method)
    result = step.fit(train).transform(test)
    assert result["x"].tolist() == pytest.approx(expected)
    assert result.index.equals(test.index)
    pd.testing.assert_frame_equal(test, original)
    pd.testing.assert_frame_equal(train, pd.DataFrame({"x": train_values}))


@pytest.mark.parametrize("method", METHODS)
def test_constant_and_missing(method):
    """Les constantes deviennent nulles et les valeurs manquantes restent manquantes."""
    df = pd.DataFrame({"x": pd.array([5, None, 5], dtype="Int64"), "y": [2, 4, 6]})
    step = registry.create("preprocessing", "scale", method=method)
    result = step.fit(df).transform(df)
    assert result["x"].dropna().tolist() == [0, 0]
    assert pd.isna(result.loc[1, "x"])
    assert result["y"].nunique() == 3


def test_default_standard_scaling():
    """Par défaut, seules les variables numériques sont centrées et réduites."""
    df = pd.DataFrame({"x": [1, 2, 3], "code": ["01", "02", "03"], "ok": [True, False, True]})
    step = registry.create("preprocessing", "scale")
    result = step.fit(df).transform(df)
    assert result["x"].mean() == pytest.approx(0)
    assert result["x"].std(ddof=0) == pytest.approx(1)
    pd.testing.assert_frame_equal(result[["code", "ok"]], df[["code", "ok"]])


def test_column_order_and_selection():
    """Associe chaque échelle au bon nom même si les colonnes changent de position."""
    train = pd.DataFrame({"a": [0, 2], "b": [10, 30], "c": [2, 4]})
    test = pd.DataFrame({"b": [15], "c": [7], "a": [1]})
    step = registry.create("preprocessing", "scale", method="minmax", columns=" b, a, b ")
    result = step.fit(train).transform(test)
    pd.testing.assert_frame_equal(result, pd.DataFrame({"b": [0.25], "c": [7], "a": [0.5]}))


def test_no_numeric_columns():
    """Une nouvelle colonne numérique ne doit pas être apprise pendant transform."""
    train = pd.DataFrame({"ville": ["Lyon"]})
    test = train.assign(age=25)
    step = registry.create("preprocessing", "scale")
    pd.testing.assert_frame_equal(step.fit(train).transform(test), test)


def test_refit():
    """Un nouvel apprentissage remplace la sélection et les paramètres précédents."""
    step = registry.create("preprocessing", "scale")
    df = pd.DataFrame({"y": [2, 6]})
    with pytest.raises(RuntimeError, match="fit"):
        step.transform(df)
    step.fit(pd.DataFrame({"x": [0, 2]}))
    assert step.fit(df).transform(df)["y"].tolist() == [-1, 1]


@pytest.mark.parametrize("params", [{"columns": ", ,"}, {"method": "inconnue"}])
def test_invalid_params(params):
    """Refuse une liste mal formée ou une méthode inconnue."""
    with pytest.raises(InvalidParamsError):
        registry.create("preprocessing", "scale", **params)


@pytest.mark.parametrize("data", [{"y": [1]}, {"x": ["Paris"]}, {"x": [float("inf")]}])
def test_invalid_column(data):
    """Vérifie la présence, le type et les valeurs infinies en entrée des deux méthodes."""
    step = registry.create("preprocessing", "scale", columns="x")
    df = pd.DataFrame(data)
    with pytest.raises(DataValidationError, match="x"):
        step.fit(df)
    step.fit(pd.DataFrame({"x": [1, 2]}))
    with pytest.raises(DataValidationError, match="x"):
        step.transform(df)


@pytest.mark.parametrize("method", METHODS)
def test_all_missing(method):
    """Une échelle ne peut pas être apprise sur une colonne entièrement vide."""
    step = registry.create("preprocessing", "scale", method=method)
    with pytest.raises(DataValidationError, match="x"):
        step.fit(pd.DataFrame({"x": [float("nan")]}))


def test_odisse_recipe():
    """Impute puis standardise les taux Odissé en conservant les codes régionaux."""
    df = read_table(str(DATA / "odisse_extrait.csv"))
    recipe = Recipe([RecipeStep("impute"), RecipeStep("scale")])
    result = recipe.fit(df).transform(df)
    series = result["taux_actes_grippe_sos"]
    assert series.notna().all()
    assert series.mean() == pytest.approx(0)
    assert series.std(ddof=0) == pytest.approx(1)
    pd.testing.assert_series_equal(result["region"], df["region"])


def test_sentinelles_minmax():
    """Ramène l'incidence entre zéro et un sans transformer les semaines."""
    df = pd.read_csv(DATA / "sentinelles_extrait.csv", comment="#", encoding="iso-8859-1")
    step = registry.create("preprocessing", "scale", method="minmax", columns="inc100")
    result = step.fit(df).transform(df)
    assert result["inc100"].min() == pytest.approx(0)
    assert result["inc100"].max() == pytest.approx(1)
    pd.testing.assert_series_equal(result["inc100"].isna(), df["inc100"].isna())
    pd.testing.assert_series_equal(result["week"], df["week"])
