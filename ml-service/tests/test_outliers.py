"""Détection des valeurs aberrantes sur des tableaux simples et les deux extraits réels."""

from pathlib import Path

import pandas as pd
import pytest

from epiveille_ml.core import registry
from epiveille_ml.core.errors import DataValidationError, InvalidParamsError
from epiveille_ml.data.loader import read_table
from epiveille_ml.preprocessing.recipe import Recipe, RecipeStep

DATA = Path(__file__).parent / "data"


@pytest.mark.parametrize(
    "method, train, lower, upper",
    [("iqr", [0, 2, 4, 6, 8], -4, 12), ("zscore", [2, 6], 1, 7)],
)
@pytest.mark.parametrize("action", ["clip", "remove", "flag"])
def test_training_bounds(method, train, lower, upper, action):
    """Applique les bornes du fit, conserve les deux limites et ignore les valeurs absentes."""
    data = pd.DataFrame({"x": [lower - 10, lower, upper, upper + 10, None]}, index=[4, 4, 7, 9, 2])
    original = data.copy()
    step = registry.create("preprocessing", "outliers", method=method, action=action)
    result = step.fit(pd.DataFrame({"x": train})).transform(data)
    pd.testing.assert_frame_equal(data, original)
    if action == "clip":
        assert result["x"].iloc[:4].tolist() == [lower, lower, upper, upper]
        assert pd.isna(result["x"].iloc[4])
    elif action == "remove":
        pd.testing.assert_frame_equal(result, data.iloc[[1, 2, 4]])
    else:
        assert result["x_outlier"].tolist() == [True, False, False, True, False]
        pd.testing.assert_series_equal(result["x"], original["x"])


def test_default_clip_nullable_integer():
    """Le plafonnement par défaut accepte une borne fractionnaire sur des entiers."""
    df = pd.DataFrame({"x": pd.array([10, 12, 14, 15, 100, None], dtype="Int64")})
    step = registry.create("preprocessing", "outliers")
    result = step.fit(df).transform(df)
    assert result["x"].iloc[4] == 19.5
    assert pd.isna(result["x"].iloc[5])
    assert df["x"].iloc[4] == 100


def test_remove_multiple_columns():
    """Une seule anomalie suffit pour écarter la ligne, hors colonnes non sélectionnées."""
    train = pd.DataFrame({"a": [0, 2], "b": [10, 20]})
    test = pd.DataFrame({"a": [0, 1, 50], "b": [80, 15, 10], "c": [0, 999, 0]})
    step = registry.create("preprocessing", "outliers", action="remove", columns=" b, a, b ")
    pd.testing.assert_frame_equal(step.fit(train).transform(test), test.iloc[[1]])


def test_custom_factor_and_auto_selection():
    """Le facteur modifie le seuil sans transformer les codes ou les booléens."""
    train = pd.DataFrame({"x": [2, 6], "code": ["01", "02"], "ok": [True, False]})
    step = registry.create("preprocessing", "outliers", method="zscore", factor=1, action="flag")
    test = train.assign(x=[6, 7])
    result = step.fit(train).transform(test)
    assert result["x_outlier"].tolist() == [False, True]
    pd.testing.assert_frame_equal(result.drop(columns="x_outlier"), test)


def test_constant_zscore():
    """Un écart-type nul ne permet pas de calculer un z-score."""
    step = registry.create("preprocessing", "outliers", method="zscore", action="flag")
    result = step.fit(pd.DataFrame({"x": [2, 2]})).transform(pd.DataFrame({"x": [2, 5]}))
    assert not result["x_outlier"].any()


def test_zero_iqr():
    """Des quartiles égaux permettent encore de repérer une valeur isolée."""
    df = pd.DataFrame({"x": [1, 1, 1, 1, 100]})
    step = registry.create("preprocessing", "outliers", action="flag")
    assert step.fit(df).transform(df)["x_outlier"].tolist() == [False] * 4 + [True]


def test_refit():
    """Le nouvel apprentissage remplace les bornes et les colonnes précédentes."""
    step = registry.create("preprocessing", "outliers")
    df = pd.DataFrame({"x": [1, 2]})
    with pytest.raises(RuntimeError, match="fit"):
        step.transform(df)
    step.fit(pd.DataFrame({"y": [10, 20]}))
    pd.testing.assert_frame_equal(step.fit(df).transform(df), df)


@pytest.mark.parametrize(
    "params",
    [{"method": "autre"}, {"action": "autre"}, {"factor": 0.1}, {"factor": 11}, {"columns": ","}],
)
def test_invalid_params(params):
    """Refuse les méthodes, actions, seuils et sélections invalides."""
    with pytest.raises(InvalidParamsError):
        registry.create("preprocessing", "outliers", **params)


@pytest.mark.parametrize("data", [{"y": [1]}, {"x": ["Paris"]}, {"x": [float("inf")]}])
def test_invalid_column(data):
    """Une colonne demandée doit rester présente, numérique et sans infini."""
    step = registry.create("preprocessing", "outliers", columns="x")
    df = pd.DataFrame(data)
    with pytest.raises(DataValidationError, match="x"):
        step.fit(df)
    step.fit(pd.DataFrame({"x": [1, 2]}))
    with pytest.raises(DataValidationError, match="x"):
        step.transform(df)


def test_all_missing():
    """Refuse d'apprendre des bornes sans aucune observation."""
    step = registry.create("preprocessing", "outliers")
    with pytest.raises(DataValidationError, match="x"):
        step.fit(pd.DataFrame({"x": [float("nan")]}))


def test_flag_collision():
    """Un indicateur ne doit jamais écraser une colonne existante."""
    step = registry.create("preprocessing", "outliers", action="flag")
    df = pd.DataFrame({"x": [1, 2]})
    with pytest.raises(DataValidationError, match="x_outlier"):
        step.fit(df).transform(df.assign(x_outlier=False))


def test_odisse_peaks():
    """Signale les deux pics Odissé sans modifier les taux observés."""
    df = read_table(str(DATA / "odisse_extrait.csv"))
    name = "taux_passages_grippe_sau"
    step = registry.create("preprocessing", "outliers", columns=name, action="flag")
    result = step.fit(df).transform(df)
    peaks = result.loc[result[f"{name}_outlier"], name]
    assert sorted(peaks) == pytest.approx([2400, 6060.606061])
    pd.testing.assert_series_equal(result[name], df[name])


def test_sentinelles_recipe():
    """Filtre les pics Sentinelles avant la mise à l'échelle en conservant la ligne vide."""
    df = pd.read_csv(DATA / "sentinelles_extrait.csv", comment="#", encoding="iso-8859-1")
    recipe = Recipe(
        [
            RecipeStep("outliers", {"columns": "inc100", "action": "remove"}),
            RecipeStep("scale", {"columns": "inc100", "method": "minmax"}),
        ]
    )
    result = recipe.fit(df).transform(df)
    assert result.index.equals(df.index[df["inc100"] != 762])
    assert result["inc100"].isna().sum() == 1
    assert result["inc100"].max() == pytest.approx(1)
