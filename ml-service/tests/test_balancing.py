"""Équilibrage des classes réservé à l'entraînement et rejeu des recettes."""

from pathlib import Path

import pandas as pd
import pytest

from epiveille_ml.core import registry
from epiveille_ml.core.errors import DataValidationError, InvalidParamsError
from epiveille_ml.data.loader import read_table
from epiveille_ml.preprocessing.recipe import Recipe, RecipeStep

DATA = Path(__file__).parent / "data"
METHODS = ["oversample", "undersample", "smote"]


@pytest.mark.parametrize("method, size", [("oversample", 5), ("undersample", 2), ("smote", 5)])
def test_multiclass_balancing(method, size):
    """Les trois méthodes équilibrent plusieurs classes de manière reproductible."""
    df = pd.DataFrame(
        {"x": range(10), "classe": ["A"] * 5 + ["B"] * 3 + ["C"] * 2, "z": range(10, 20)},
        index=[1, 1, 2, 2, 3, 3, 4, 4, 5, 5],
    )
    original = df.copy()
    step = registry.create("preprocessing", "balance", target="classe", method=method)
    result = step.fit_resample(df)
    assert result["classe"].value_counts().to_dict() == {"A": size, "B": size, "C": size}
    assert result.columns.equals(df.columns)
    assert result.index.is_unique
    pd.testing.assert_frame_equal(step.fit_resample(df), result)
    pd.testing.assert_frame_equal(df, original)
    pd.testing.assert_frame_equal(step.transform(df), original)


def test_smote_interpolates_integers():
    """Deux voisins minoritaires suffisent et les valeurs synthétiques restent décimales."""
    df = pd.DataFrame({"x": [10, 20, 30, 40, 0, 1], "y": [0, 0, 0, 0, 1, 1]})
    step = registry.create("preprocessing", "balance", target="y")
    result = step.fit_resample(df)
    assert result["x"].iloc[6:].between(0, 1, inclusive="neither").all()
    assert result["y"].iloc[6:].tolist() == [1, 1]
    pd.testing.assert_series_equal(result["y"].iloc[:6], df["y"])


@pytest.mark.parametrize("method", METHODS)
def test_already_balanced(method):
    """Un jeu équilibré conserve ses lignes, ses index et ses types."""
    df = pd.DataFrame({"x": [1, 2], "y": [False, True]}, index=[4, 9])
    step = registry.create("preprocessing", "balance", method=method, target="y")
    result = step.fit_resample(df)
    pd.testing.assert_frame_equal(result, df)
    assert result is not df


@pytest.mark.parametrize("method", METHODS)
def test_recipe_training_only(method):
    """Le test conserve sa distribution et la prédiction fonctionne sans cible."""
    train = pd.DataFrame({"x": range(6), "y": [0, 0, 0, 0, 1, 1]})
    test = pd.DataFrame({"x": [50, 60, 70], "y": [1, 0, 1]}, index=[9, 3, 7])
    recipe = Recipe([RecipeStep("balance", {"target": "y", "method": method})])
    replay = Recipe.from_dict(recipe.to_dict())
    balanced = replay.fit_resample(train)
    assert balanced["y"].value_counts().nunique() == 1
    pd.testing.assert_frame_equal(replay.transform(test), test)
    pd.testing.assert_frame_equal(replay.transform(test[["x"]]), test[["x"]])
    assert replay.fit(train) is replay
    pd.testing.assert_frame_equal(replay.transform(train), train)


def test_steps_before_and_after_balance():
    """L'imputation précède le tirage et la moyenne est apprise sur le tableau équilibré."""
    df = pd.DataFrame({"x": [0, None, 0, 10], "y": ["A", "A", "A", "B"]})
    recipe = Recipe(
        [
            RecipeStep("impute", {"columns": "x"}),
            RecipeStep("balance", {"target": "y", "method": "oversample"}),
            RecipeStep("scale", {"columns": "x"}),
        ]
    )
    result = recipe.fit_resample(df)
    assert result["x"].tolist() == pytest.approx([-1, -1, -1, 1, 1, 1])
    test = pd.DataFrame({"x": [5, None]})
    assert recipe.transform(test)["x"].tolist() == pytest.approx([0, -1])


@pytest.mark.parametrize("params", [{}, {"target": " "}, {"target": "y", "method": "autre"}])
def test_invalid_params(params):
    """Une cible et une méthode reconnue sont requises."""
    with pytest.raises(InvalidParamsError):
        registry.create("preprocessing", "balance", **params)


@pytest.mark.parametrize(
    "values, message",
    [
        ([1, 1, 1], "deux classes"),
        ([0, 1, None], "manquantes"),
        ([0, 1, float("inf")], "infinie"),
        ([0.1, 0.2, 0.3], "classification"),
        ([0, 0, 1], "deux observations"),
    ],
)
def test_invalid_target(values, message):
    """Explique pourquoi le rééchantillonnage de la cible est impossible."""
    step = registry.create("preprocessing", "balance", target="y")
    with pytest.raises(DataValidationError, match=message):
        step.fit_resample(pd.DataFrame({"x": [1, 2, 3], "y": values}))


def test_target_required_only_for_training():
    """La cible doit être présente pour construire le tableau d'entraînement."""
    step = registry.create("preprocessing", "balance", target="y")
    with pytest.raises(DataValidationError, match="introuvable"):
        step.fit_resample(pd.DataFrame({"x": [1, 2]}))


@pytest.mark.parametrize("value", ["texte", None, float("inf")])
def test_smote_invalid_features(value):
    """Les données à interpoler doivent être numériques, complètes et finies."""
    df = pd.DataFrame({"x": [1, 2, 3, 4, value], "y": [0, 0, 0, 1, 1]})
    step = registry.create("preprocessing", "balance", target="y")
    with pytest.raises(DataValidationError, match="SMOTE"):
        step.fit_resample(df)


def test_odisse_oversampling():
    """Suréchantillonne les classes d'âge sans altérer les lignes brutes Odissé."""
    df = read_table(str(DATA / "odisse_extrait.csv"))
    target = "sursaud_cl_age_gene"
    step = registry.create("preprocessing", "balance", method="oversample", target=target)
    result = step.fit_resample(df)
    assert result[target].value_counts().eq(df[target].value_counts().max()).all()
    pd.testing.assert_frame_equal(result.iloc[: len(df)], df)


def test_sentinelles_undersampling():
    """Le sous-échantillonnage retient une observation par région de l'extrait."""
    df = pd.read_csv(DATA / "sentinelles_extrait.csv", comment="#", encoding="iso-8859-1")
    step = registry.create("preprocessing", "balance", method="undersample", target="geo_name")
    result = step.fit_resample(df)
    assert result["geo_name"].is_unique
    assert set(result["geo_name"]) == set(df["geo_name"])
    pd.testing.assert_series_equal(result.dtypes, df.dtypes)
