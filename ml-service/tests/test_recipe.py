"""Apprentissage, configuration JSON et rejeu des recettes de prétraitement."""

import json
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from epiveille_ml.core.errors import DataValidationError, InvalidParamsError, UnknownAlgorithmError
from epiveille_ml.data.connectors import sentinelles
from epiveille_ml.data.loader import read_table
from epiveille_ml.preprocessing.recipe import Recipe, RecipeStep
from epiveille_ml.preprocessing.splitting import split

DATA = Path(__file__).parent / "data"


def test_empty_recipe():
    """Une recette vide conserve les données et leur index."""
    df = pd.DataFrame({"x": [1, None]}, index=[8, 2])
    recipe = Recipe()
    original = df.copy()
    for apply in (recipe.transform, recipe.fit_resample, recipe.transform):
        result = apply(df)
        assert result is not df
        pd.testing.assert_frame_equal(result, original)
        result.iloc[0, 0] = 99
        pd.testing.assert_frame_equal(df, original)
    assert recipe.to_dict() == {"steps": []}


def test_fit_required():
    """Une recette non vide doit être apprise avant son rejeu."""
    recipe = Recipe([RecipeStep("impute")])
    with pytest.raises(RuntimeError, match="fit"):
        recipe.transform(pd.DataFrame({"x": [1]}))


def test_refit_replaces_training_statistics():
    """Un nouvel apprentissage remplace la médiane sans modifier les données de test."""
    recipe = Recipe([RecipeStep("impute")])
    test = pd.DataFrame({"x": [None, 1000]})
    original = test.copy()
    for median in (10, 50):
        train = pd.DataFrame({"x": [median - 1, median + 1]})
        assert recipe.fit(train) is recipe
        assert recipe.transform(test)["x"].tolist() == [median, 1000]
    pd.testing.assert_frame_equal(test, original)


def test_order_changes_result():
    """Imputer avant la suppression des doublons peut créer une ligne identique."""
    df = pd.DataFrame({"x": [1, None, 1]})
    original = df.copy()
    steps = [RecipeStep("impute"), RecipeStep("drop_duplicates")]
    first = Recipe(steps).fit_resample(df)
    second = Recipe(steps[::-1]).fit_resample(df)
    assert first["x"].tolist() == [1]
    assert second["x"].tolist() == [1, 1]
    pd.testing.assert_frame_equal(df, original)


def test_json_round_trip():
    """Le JSON conserve les réglages, sans inclure les valeurs apprises."""
    config = {
        "steps": [
            {"key": "impute", "params": {"columns": "âge", "strategy": "median"}},
            {"key": "scale", "params": {"method": "minmax"}},
        ]
    }
    train = pd.DataFrame({"âge": [10, 30, None]})
    recipe = Recipe.from_dict(config).fit(train)
    data = json.loads(json.dumps(recipe.to_dict(), allow_nan=False))
    assert data == config
    replay = Recipe.from_dict(data)
    with pytest.raises(RuntimeError, match="fit"):
        replay.transform(train)
    pd.testing.assert_frame_equal(replay.fit_resample(train), recipe.transform(train))


def test_optional_params():
    """Une étape sans paramètres utilise les valeurs par défaut du registre."""
    recipe = Recipe.from_dict({"steps": [{"key": "impute"}]})
    df = pd.DataFrame({"x": [1, 2, 9, None]})
    assert recipe.fit_resample(df)["x"].tolist() == [1, 2, 9, 2]


def test_export_is_independent():
    """Modifier le dictionnaire exporté ne doit pas changer la recette d'origine."""
    recipe = Recipe([RecipeStep("impute", {"strategy": "median"})])
    data = recipe.to_dict()
    data["steps"][0]["params"]["strategy"] = "mean"
    assert recipe.steps[0].params["strategy"] == "median"


def test_import_is_independent():
    """Modifier la configuration fournie après import ne change pas la recette."""
    data = {"steps": [{"key": "impute", "params": {"strategy": "median"}}]}
    recipe = Recipe.from_dict(data)
    data["steps"][0]["params"]["strategy"] = "mean"
    assert recipe.steps[0].params["strategy"] == "median"


@pytest.mark.parametrize("change", ["add", "replace", "params", "order", "clear"])
def test_changed_recipe_requires_refit(change):
    """Un changement de configuration invalide les étapes précédemment apprises."""
    df = pd.DataFrame({"x": [1, 2, 9, None]})
    recipe = Recipe([RecipeStep("impute", {"strategy": "median"}), RecipeStep("scale")])
    recipe.fit(df)
    if change == "add":
        recipe.steps.append(RecipeStep("drop_duplicates"))
    elif change == "replace":
        recipe.steps[1] = RecipeStep("drop_duplicates")
    elif change == "params":
        recipe.steps[0].params["strategy"] = "mean"
    elif change == "clear":
        recipe.steps.clear()
    else:
        recipe.steps.reverse()
    with pytest.raises(RuntimeError, match="fit"):
        recipe.transform(df)
    train = recipe.fit_resample(df)
    result = recipe.transform(df)
    pd.testing.assert_frame_equal(train, result)
    if change == "clear":
        pd.testing.assert_frame_equal(result, df)
        assert train is not df and result is not df


@pytest.mark.parametrize(
    "config",
    [
        {},
        {"steps": None},
        {"steps": {}},
        {"steps": [None]},
        {"steps": [{"params": {}}]},
        {"steps": [{"key": " "}]},
        {"steps": [{"key": "impute", "params": None}]},
        {"steps": [{"key": "impute", "params": []}]},
    ],
    ids=["absent", "null", "objet", "etape-vide", "sans-cle", "cle-vide", "params-null", "liste"],
)
def test_invalid_configuration(config):
    """Une structure JSON invalide doit produire une erreur métier exploitable par l'API."""
    with pytest.raises(DataValidationError):
        Recipe.from_dict(config)


@pytest.mark.parametrize(
    "step, error",
    [
        (RecipeStep("inconnue"), UnknownAlgorithmError),
        (RecipeStep("impute", {"strategy": "inconnue"}), InvalidParamsError),
        (RecipeStep("scale", {"columns": "absente"}), DataValidationError),
    ],
)
def test_failed_fit_cannot_be_replayed(step, error):
    """Un échec en cours d'apprentissage ne laisse pas une recette partielle utilisable."""
    df = pd.DataFrame({"x": [1, 2]})
    recipe = Recipe([RecipeStep("impute"), step])
    with pytest.raises(error):
        recipe.fit(df)
    with pytest.raises(RuntimeError, match="fit"):
        recipe.transform(df)


def test_upload_recipe(tmp_path: Path):
    """Un import enchaîne imputation, encodage, sélection et mise à l'échelle sans fuite."""
    path = tmp_path / "import.csv"
    path.write_text("age,ville,fixe\n10,A,1\n30,B,1\n,A,1\n", encoding="utf-8")
    train = read_table(str(path))
    test = pd.DataFrame({"age": [None, 50], "ville": ["C", "A"], "fixe": [5, 6]})
    original = test.copy()
    recipe = Recipe(
        [
            RecipeStep("impute", {"columns": "age"}),
            RecipeStep("one_hot", {"columns": "ville"}),
            RecipeStep("variance_threshold"),
            RecipeStep("scale", {"columns": "age", "method": "minmax"}),
        ]
    )
    train_ready = recipe.fit_resample(train)
    result = recipe.transform(test)
    assert list(result) == list(train_ready) == ["age", "ville_A", "ville_B"]
    assert result["age"].tolist() == pytest.approx([0.5, 2])
    assert result["ville_A"].tolist() == [0, 1]
    assert result["ville_B"].tolist() == [0, 0]
    pd.testing.assert_frame_equal(test, original)


def test_balancing_only_during_training():
    """L'équilibrage préserve la distribution du test et permet de prédire sans cible."""
    train = pd.DataFrame({"x": [0, 0, 0, 10], "y": ["A", "A", "A", "B"]})
    test = pd.DataFrame({"x": [0, 5, 10], "y": ["A", "A", "B"]}, index=[8, 1, 7])
    recipe = Recipe(
        [
            RecipeStep("balance", {"method": "oversample", "target": "y"}),
            RecipeStep("scale", {"columns": "x"}),
        ]
    )
    balanced = recipe.fit_resample(train)
    assert balanced["y"].value_counts().to_dict() == {"A": 3, "B": 3}
    result = recipe.transform(test)
    pd.testing.assert_series_equal(result["y"], test["y"])
    assert result["x"].tolist() == pytest.approx([-1, 0, 1])
    pd.testing.assert_frame_equal(recipe.transform(test[["x"]]), result[["x"]])


def test_odisse_temporal_recipe():
    """L'imputation du taux SOS Odissé utilise uniquement les semaines précédentes."""
    df = read_table(str(DATA / "odisse_extrait.csv"))
    name = "taux_actes_grippe_sos"
    train, test = split(df, name, method="temporal", time_column="semaine")
    recipe = Recipe(
        [
            RecipeStep("rename_columns", {"mapping": f"{name}:sos"}),
            RecipeStep("impute", {"columns": "sos"}),
            RecipeStep("scale", {"method": "minmax", "columns": "sos"}),
        ]
    )
    result = recipe.fit(train).transform(test)
    missing = test[name].isna()
    assert missing.any()
    rates = train[name]
    expected = (rates.median() - rates.min()) / (rates.max() - rates.min())
    assert result.loc[missing, "sos"].tolist() == pytest.approx([expected] * int(missing.sum()))
    pd.testing.assert_series_equal(result["region"], test["region"])


def test_sentinelles_temporal_recipe():
    """Les décalages de Sentinelles utilisent l'historique de la bonne région."""
    df = sentinelles.parse((DATA / "sentinelles_extrait.csv").read_bytes(), as_of=date(2026, 12, 2))
    train, test = split(df, "value", method="temporal", time_column="week")
    recipe = Recipe(
        [
            RecipeStep("lags", {"column": "value", "lags": "1"}),
            RecipeStep("rolling_mean", {"column": "value", "window": 2}),
        ]
    )
    result = recipe.fit(train).transform(test).set_index("region_code")
    assert result.loc["44", "value_lag1"] == 108
    assert result.loc["44", "value_rolling_mean_2"] == 114
    assert pd.isna(result.loc["84", "value_lag1"])
    assert len(result) == len(test)
