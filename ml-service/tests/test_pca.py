"""Réduction de dimension et rejeu des axes de l'ACP sur de nouvelles observations."""

from pathlib import Path

import pandas as pd
import pytest

from epiveille_ml.core import registry
from epiveille_ml.core.errors import DataValidationError, InvalidParamsError
from epiveille_ml.data.loader import read_table
from epiveille_ml.preprocessing.recipe import Recipe, RecipeStep

DATA = Path(__file__).parent / "data"


def test_selected_columns():
    """Conserve la cible, les identifiants et l'index sans les inclure dans l'ACP."""
    df = pd.DataFrame(
        {"id": [10, 20, 30], "a": [1, 2, 3], "b": [2, 4, 6], "y": [1, 0, 1]}, index=[4, 1, 4]
    )
    original = df.copy()
    step = registry.create("preprocessing", "pca", columns=" a, b, a ", n_components=1)
    result = step.fit(df).transform(df)
    assert list(result) == ["id", "y", "PC1"]
    pd.testing.assert_frame_equal(result[["id", "y"]], original[["id", "y"]])
    pd.testing.assert_frame_equal(df, original)
    assert result["PC1"].abs().tolist() == pytest.approx([5**0.5, 0, 5**0.5])
    pd.testing.assert_frame_equal(step.transform(df[["b", "a"]]), result[["PC1"]])


def test_training_axes():
    """Le centre et les axes restent ceux de l'entraînement, même pour une seule ligne."""
    train = pd.DataFrame({"a": [-2, 0, 2], "b": [5, 5, 5]})
    step = registry.create("preprocessing", "pca", n_components=1)
    step.fit(train)
    test = pd.DataFrame({"b": [500], "a": [8], "nouvelle": [42]})
    result = step.transform(test)
    assert abs(result["PC1"].iat[0]) == pytest.approx(8)
    assert result["nouvelle"].iat[0] == 42


def test_default_columns_and_refit():
    """Sélectionne les nombres par défaut et renouvelle les axes à chaque apprentissage."""
    step = registry.create("preprocessing", "pca")
    df = pd.DataFrame({"a": [1, 3, 5], "b": [2, 1, 6], "ok": [True, False, True], "code": "01"})
    with pytest.raises(RuntimeError, match="fit"):
        step.transform(df)
    step.fit(df.rename(columns={"a": "x"}))
    result = step.fit(df).transform(df)
    assert list(result) == ["ok", "code", "PC1", "PC2"]
    assert list(step.transform(df.iloc[:0])) == list(result)


@pytest.mark.parametrize("params", [{"n_components": 0}, {"n_components": 51}, {"columns": ","}])
def test_invalid_params(params):
    """Vérifie les limites du registre et refuse une liste de colonnes mal formée."""
    with pytest.raises(InvalidParamsError):
        registry.create("preprocessing", "pca", **params)


@pytest.mark.parametrize(
    "data, message",
    [
        ({"a": ["A", "B"]}, "numérique"),
        ({"a": [1], "b": [2]}, "observations"),
        ({"a": [1, 2]}, "maximum"),
        ({"a": [1, 1], "b": [2, 2]}, "constantes"),
    ],
)
def test_invalid_training(data, message):
    """Signale les dimensions insuffisantes ou l'absence de variance."""
    step = registry.create("preprocessing", "pca")
    with pytest.raises(DataValidationError, match=message):
        step.fit(pd.DataFrame(data))


@pytest.mark.parametrize(
    "data, message",
    [
        ({"b": [1, 2]}, "introuvable"),
        ({"a": ["A", "B"]}, "numérique"),
        ({"a": [1, None]}, "manquantes"),
        ({"a": [1, float("inf")]}, "infinie"),
        ({"a": [1, 2], "PC1": [3, 4]}, "existe déjà"),
    ],
)
def test_invalid_inputs(data, message):
    """Contrôle les colonnes à l'apprentissage et au rejeu."""
    step = registry.create("preprocessing", "pca", columns="a", n_components=1)
    df = pd.DataFrame(data)
    with pytest.raises(DataValidationError, match=message):
        step.fit(df)
    step.fit(pd.DataFrame({"a": [1, 2]}))
    with pytest.raises(DataValidationError, match=message):
        step.transform(df)


def test_odisse_recipe():
    """Réduit les trois taux Odissé après imputation et standardisation."""
    df = read_table(str(DATA / "odisse_extrait.csv"))
    columns = ",".join(name for name in df if name.startswith("taux_"))
    recipe = Recipe(
        [RecipeStep("impute"), RecipeStep("scale"), RecipeStep("pca", {"columns": columns})]
    )
    result = Recipe.from_dict(recipe.to_dict()).fit_resample(df)
    assert result.shape == (len(df), len(df.columns) - 1)
    assert result[["PC1", "PC2"]].notna().all().all()
    pd.testing.assert_series_equal(result["region"], df["region"])


def test_sentinelles():
    """Préserve la semaine et le code géographique numériques de Sentinelles."""
    df = pd.read_csv(DATA / "sentinelles_extrait.csv", comment="#", encoding="iso-8859-1")
    df = df.dropna(subset=["inc100", "inc100_low", "inc100_up"])
    step = registry.create("preprocessing", "pca", columns="inc100,inc100_low,inc100_up")
    result = step.fit(df).transform(df)
    assert result.shape == (len(df), len(df.columns) - 1)
    pd.testing.assert_frame_equal(result[["week", "geo_insee"]], df[["week", "geo_insee"]])
