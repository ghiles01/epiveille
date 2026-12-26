"""Sélection de variables par variance, corrélation et importance dans une forêt aléatoire."""

from pathlib import Path

import pandas as pd
import pytest

from epiveille_ml.core import registry
from epiveille_ml.core.errors import DataValidationError, InvalidParamsError
from epiveille_ml.data.loader import read_table
from epiveille_ml.preprocessing.recipe import Recipe, RecipeStep

DATA = Path(__file__).parent / "data"
FILTERS = ["variance_threshold", "correlation_filter"]


def test_variance_default():
    """Retire les constantes, y compris décimales, en ignorant les valeurs manquantes."""
    df = pd.DataFrame({"a": [0.1] * 3, "b": [3, None, 3], "c": [1, None, 2], "code": ["01"] * 3})
    step = registry.create("preprocessing", "variance_threshold")
    pd.testing.assert_frame_equal(step.fit(df).transform(df), df[["c", "code"]])


def test_population_variance_threshold():
    """La variance de population de 0 et 2 vaut 1 et atteint exactement le seuil."""
    df = pd.DataFrame({"a": [0, 2], "b": [0, 3], "c": [0, 0.1]})
    step = registry.create("preprocessing", "variance_threshold", threshold=1)
    pd.testing.assert_frame_equal(step.fit(df).transform(df), df[["b"]])


def test_variance_without_observation():
    """Une colonne numérique vide ne permet pas d'estimer la variance."""
    step = registry.create("preprocessing", "variance_threshold")
    with pytest.raises(DataValidationError, match="vide"):
        step.fit(pd.DataFrame({"vide": [float("nan")]}))


def test_positive_and_negative_correlation():
    """Les corrélations parfaites des deux signes conduisent à garder la première variable."""
    df = pd.DataFrame({"a": [1, 2, 3], "b": [3, 2, 1], "c": [2, 4, 6]})
    step = registry.create("preprocessing", "correlation_filter")
    pd.testing.assert_frame_equal(step.fit(df).transform(df), df[["a"]])


def test_strict_correlation_threshold():
    """Une corrélation égale au seuil maximal reste autorisée."""
    df = pd.DataFrame({"a": [1, 2, 3], "b": [3, 2, 1]})
    step = registry.create("preprocessing", "correlation_filter", threshold=1)
    pd.testing.assert_frame_equal(step.fit(df).transform(df), df)


def test_excluded_column_cannot_exclude_another():
    """La somme b est corrélée à a et c, mais a et c sont indépendantes ici."""
    df = pd.DataFrame({"a": [0, 0, 1, 1], "b": [0, 1, 1, 2], "c": [0, 1, 0, 1]})
    step = registry.create("preprocessing", "correlation_filter", threshold=0.7)
    pd.testing.assert_frame_equal(step.fit(df).transform(df), df[["a", "c"]])


def test_undefined_correlations():
    """Les constantes et les paires avec une seule valeur commune ne sont pas corrélables."""
    df = pd.DataFrame({"a": [1, 2, None], "b": [None, 2, 4], "c": [1, 1, 1]})
    step = registry.create("preprocessing", "correlation_filter")
    pd.testing.assert_frame_equal(step.fit(df).transform(df), df)


@pytest.mark.parametrize("key", FILTERS)
def test_fit_and_refit(key):
    """La sélection dépend du dernier apprentissage et laisse le tableau de test intact."""
    train = pd.DataFrame(
        {"a": [1, 2, 3], "b": [2, 4, 6] if key == "correlation_filter" else [5] * 3}
    )
    test = pd.DataFrame({"a": [1, 2, 3], "b": [4, 1, 4]}, index=[4, 2, 2])
    original = test.copy()
    step = registry.create("preprocessing", key)
    with pytest.raises(RuntimeError, match="fit"):
        step.transform(test)
    pd.testing.assert_frame_equal(step.fit(train).transform(test), original[["a"]])
    pd.testing.assert_frame_equal(test, original)
    pd.testing.assert_frame_equal(step.fit(test).transform(test), original)


@pytest.mark.parametrize("key", FILTERS)
def test_non_numeric_columns(key):
    """Préserve les colonnes texte, booléennes et temporelles."""
    df = pd.DataFrame(
        {"code": ["01", "02"], "ok": [True, False], "jour": pd.date_range("2026-01-01", periods=2)}
    )
    step = registry.create("preprocessing", key)
    pd.testing.assert_frame_equal(step.fit(df).transform(df), df)


@pytest.mark.parametrize("key", FILTERS)
def test_invalid_training_values(key):
    """Un apprentissage invalide ne doit pas laisser une ancienne sélection active."""
    step = registry.create("preprocessing", key)
    df = pd.DataFrame({"x": [1, 2]})
    step.fit(df)
    with pytest.raises(DataValidationError, match="x"):
        step.fit(pd.DataFrame({"x": [1, float("inf")]}))
    with pytest.raises(RuntimeError, match="fit"):
        step.transform(df)


@pytest.mark.parametrize(
    "key, threshold",
    [("variance_threshold", -1), ("correlation_filter", 0.4), ("correlation_filter", 1.1)],
)
def test_invalid_threshold(key, threshold):
    """Le registre valide les bornes des seuils."""
    with pytest.raises(InvalidParamsError):
        registry.create("preprocessing", key, threshold=threshold)


def test_odisse_recipe():
    """Les trois taux Odissé partagent une forte corrélation avec le premier taux."""
    df = read_table(str(DATA / "odisse_extrait.csv"))
    recipe = Recipe([RecipeStep("variance_threshold"), RecipeStep("correlation_filter")])
    result = recipe.fit(df).transform(df)
    expected = df.drop(columns=["taux_hospit_grippe_sau", "taux_actes_grippe_sos"])
    pd.testing.assert_frame_equal(result, expected)


def test_sentinelles_variance():
    """Le code indicateur est constant dans l'extrait brut de Sentinelles."""
    df = pd.read_csv(DATA / "sentinelles_extrait.csv", comment="#", encoding="iso-8859-1")
    step = registry.create("preprocessing", "variance_threshold")
    pd.testing.assert_frame_equal(step.fit(df).transform(df), df.drop(columns="indicator"))


@pytest.mark.parametrize("task", ["classification", "regression"])
def test_model_importance(task):
    """La cible est exclue du classement et reste facultative lors du rejeu."""
    signal = list(range(60))
    target = ["bas"] * 30 + ["haut"] * 30 if task == "classification" else signal
    train = pd.DataFrame({"y": target, "constante": 1, "signal": signal})
    original = train.copy()
    step = registry.create("preprocessing", "model_importance", target="y", task=task, top_k=1)
    with pytest.raises(RuntimeError, match="fit"):
        step.transform(train)
    result = step.fit(train).transform(train)
    pd.testing.assert_frame_equal(train, original)
    pd.testing.assert_frame_equal(result, train[["signal", "y"]])
    test = pd.DataFrame({"nouvelle": [1, 2], "signal": [20, 20]}, index=[9, 3])
    pd.testing.assert_frame_equal(step.transform(test), test[["signal"]])
    with pytest.raises(DataValidationError, match="signal"):
        step.transform(test.drop(columns="signal"))


def test_importance_refit():
    """Le dernier apprentissage remplace la sélection, y compris après un échec."""
    df = pd.DataFrame({"a": [0, 1] * 20, "y": [0, 1] * 20})
    step = registry.create("preprocessing", "model_importance", target="y")
    step.fit(df)
    other = df.rename(columns={"a": "b"})
    pd.testing.assert_frame_equal(step.fit(other).transform(other), other)
    with pytest.raises(DataValidationError, match="cible"):
        step.fit(other.drop(columns="y"))
    with pytest.raises(RuntimeError, match="fit"):
        step.transform(other)


@pytest.mark.parametrize(
    "params",
    [{}, {"target": " "}, {"target": "y", "task": "autre"}, {"target": "y", "top_k": 0}],
)
def test_importance_params(params):
    """Refuse une cible vide, une tâche inconnue ou un nombre de variables invalide."""
    with pytest.raises(InvalidParamsError):
        registry.create("preprocessing", "model_importance", **params)


@pytest.mark.parametrize(
    "task, data, message",
    [
        ("classification", {"y": [1, 2]}, "explicative"),
        ("classification", {"y": [1, 1], "x": [1, 2]}, "distinctes"),
        ("classification", {"y": [1, None], "x": [1, 2]}, "manquantes"),
        ("classification", {"y": [0.1, 0.9], "x": [1, 2]}, "classification"),
        ("classification", {"y": [0, 1], "x": ["A", "B"]}, "non numérique"),
        ("classification", {"y": [0, 1], "x": [1, None]}, "manquantes"),
        ("regression", {"y": ["A", "B"], "x": [1, 2]}, "numérique"),
        ("regression", {"y": [True, False], "x": [1, 2]}, "numérique"),
        ("regression", {"y": [1, float("inf")], "x": [1, 2]}, "infinie"),
        ("regression", {"y": [0, 1], "x": [1, float("inf")]}, "infinie"),
    ],
)
def test_importance_invalid_training(task, data, message):
    """Les données incompatibles produisent une erreur métier compréhensible."""
    step = registry.create("preprocessing", "model_importance", target="y", task=task)
    with pytest.raises(DataValidationError, match=message):
        step.fit(pd.DataFrame(data))


@pytest.mark.parametrize(
    "source, target, candidates",
    [
        ("odisse", "taux_hospit_grippe_sau", ["taux_passages_grippe_sau", "taux_actes_grippe_sos"]),
        ("sentinelles", "inc100", ["week", "geo_insee"]),
    ],
)
def test_importance_recipe(source, target, candidates):
    """Vérifie le rejeu de la recette sur les observations complètes des deux extraits."""
    if source == "odisse":
        df = read_table(str(DATA / "odisse_extrait.csv"))
    else:
        df = pd.read_csv(DATA / "sentinelles_extrait.csv", comment="#", encoding="iso-8859-1")
    train = df[[*candidates, target]].dropna()
    params = {"target": target, "task": "regression", "top_k": 1}
    recipe = Recipe([RecipeStep("model_importance", params)])
    replay = Recipe.from_dict(recipe.to_dict())
    result = replay.fit(train).transform(train)
    assert result.shape == (len(train), 2)
    assert result.columns[0] in candidates
    pd.testing.assert_series_equal(result[target], train[target])
    pd.testing.assert_frame_equal(recipe.fit(train).transform(train), result)
