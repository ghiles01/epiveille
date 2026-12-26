"""Encodage des catégories, stabilité des colonnes et intégration dans une recette."""

from pathlib import Path

import pandas as pd
import pytest

from epiveille_ml.core import registry
from epiveille_ml.core.errors import DataValidationError, InvalidParamsError
from epiveille_ml.data.loader import read_table
from epiveille_ml.preprocessing.recipe import Recipe, RecipeStep

DATA = Path(__file__).parent / "data"
pytestmark = pytest.mark.filterwarnings("error:Constructing a Categorical")


def test_one_hot_keeps_training_columns():
    """Les catégories absentes, inconnues ou manquantes ne changent pas le schéma."""
    train = pd.DataFrame({"ville": ["Paris", "Lyon"]})
    test = pd.DataFrame({"ville": ["Paris", "Lille", None], "age": [20, 30, 40]}, index=[8, 2, 2])
    step = registry.create("preprocessing", "one_hot", columns="ville")
    result = step.fit(train).transform(test)
    assert list(result) == ["age", "ville_Lyon", "ville_Paris"]
    assert result["ville_Lyon"].tolist() == [0, 0, 0]
    assert result["ville_Paris"].tolist() == [1, 0, 0]
    pd.testing.assert_series_equal(result["age"], test["age"])


def test_drop_first_per_column():
    """Retire une référence par colonne, y compris pour une colonne constante."""
    df = pd.DataFrame({"a": ["B", "A"], "b": ["x", "x"], "c": ["z", "y"]})
    step = registry.create("preprocessing", "one_hot", columns=" a,b,c,a ", drop_first=True)
    result = step.fit(df).transform(df)
    assert list(result) == ["a_B", "c_z"]
    assert result.to_numpy().tolist() == [[1, 1], [0, 0]]


def test_ordinal_declared_order():
    """Respecte l'ordre déclaré et exclut les niveaux jamais observés pendant le fit."""
    levels = ["faible", "moyen", "fort"]
    values = pd.Categorical(["fort", "faible"], categories=levels, ordered=True)
    train = pd.DataFrame({"risque": values})
    test = pd.DataFrame({"risque": ["faible", "fort", "moyen", None]}, index=[9, 8, 7, 6])
    step = registry.create("preprocessing", "ordinal", columns="risque")
    result = step.fit(train).transform(test)
    assert result.index.equals(test.index)
    assert result["risque"].iloc[:3].tolist() == [0, 1, -1]
    assert pd.isna(result.loc[6, "risque"])


def test_ordinal_sorted_and_numeric():
    """Utilise un tri reproductible et accepte des codes numériques explicitement choisis."""
    df = pd.DataFrame({"ville": ["Paris", "Lyon"], "niveau": [10, 2]})
    step = registry.create("preprocessing", "ordinal", columns="ville, niveau")
    result = step.fit(df).transform(df)
    assert result["ville"].tolist() == [1, 0]
    assert result["niveau"].tolist() == [1, 0]


@pytest.mark.parametrize("key", ["ordinal", "one_hot"])
def test_auto_selection(key):
    """Préserve les identifiants, dates et nombres et encode les catégories et booléens."""
    df = pd.DataFrame(
        {
            "code": ["01", "02", "03", "04"],
            "jour": ["2026-01-01"] * 4,
            "valeur": [1, 2, 3, 4],
            "ville": ["A", "B", "A", "B"],
            "actif": [True, False, True, False],
        }
    )
    original = df.copy()
    step = registry.create("preprocessing", key)
    result = step.fit(df).transform(df)
    pd.testing.assert_frame_equal(df, original)
    pd.testing.assert_frame_equal(result.iloc[:, :3], original.iloc[:, :3])
    if key == "ordinal":
        assert result["ville"].tolist() == [0, 1, 0, 1]
        assert result["actif"].tolist() == [1, 0, 1, 0]
    else:
        assert list(result)[3:] == ["ville_A", "ville_B", "actif_False", "actif_True"]


@pytest.mark.parametrize("key", ["ordinal", "one_hot"])
def test_no_compatible_columns(key):
    """Sans colonne compatible, le tableau reste identique."""
    df = pd.DataFrame({"age": [20, 30]})
    step = registry.create("preprocessing", key)
    pd.testing.assert_frame_equal(step.fit(df).transform(df), df)


@pytest.mark.parametrize("key", ["ordinal", "one_hot"])
def test_refit(key):
    """Un nouvel apprentissage remplace les anciennes catégories."""
    step = registry.create("preprocessing", key, columns="ville")
    df = pd.DataFrame({"ville": ["A", "B"]})
    step.fit(df)
    result = step.fit(pd.DataFrame({"ville": ["B"]})).transform(df)
    if key == "ordinal":
        assert result["ville"].tolist() == [-1, 0]
    else:
        assert list(result) == ["ville_B"]
        assert result["ville_B"].tolist() == [0, 1]


@pytest.mark.parametrize("key", ["ordinal", "one_hot"])
def test_missing_column(key):
    """Une colonne demandée doit exister à l'apprentissage et à l'application."""
    step = registry.create("preprocessing", key, columns="ville")
    df = pd.DataFrame({"age": [20]})
    with pytest.raises(DataValidationError, match="ville"):
        step.fit(df)
    step.fit(pd.DataFrame({"ville": ["A"]}))
    with pytest.raises(DataValidationError, match="ville"):
        step.transform(df)


@pytest.mark.parametrize("key", ["ordinal", "one_hot"])
def test_fit_required(key):
    """Une colonne entièrement vide ne permet pas d'apprendre un encodage."""
    step = registry.create("preprocessing", key, columns="ville")
    df = pd.DataFrame({"ville": [None]})
    with pytest.raises(DataValidationError, match="ville"):
        step.fit(df)
    with pytest.raises(RuntimeError, match="fit"):
        step.transform(df)


@pytest.mark.parametrize("key", ["ordinal", "one_hot"])
def test_invalid_selection(key):
    """Une suite de séparateurs ne déclenche pas la sélection automatique."""
    with pytest.raises(InvalidParamsError):
        registry.create("preprocessing", key, columns=", ,")


def test_one_hot_name_collision():
    """Une indicatrice ne doit pas écraser une colonne existante."""
    df = pd.DataFrame({"ville": ["Lyon"], "ville_Lyon": [5]})
    step = registry.create("preprocessing", "one_hot", columns="ville")
    with pytest.raises(DataValidationError, match="double"):
        step.fit(df).transform(df)


def test_odisse_recipe():
    """Encode les noms de régions Odissé après renommage et préserve les codes."""
    df = read_table(str(DATA / "odisse_extrait.csv"))
    recipe = Recipe(
        [
            RecipeStep("rename_columns", {"mapping": "reglib:nom"}),
            RecipeStep("one_hot", {"columns": "nom"}),
        ]
    )
    result = recipe.fit(df).transform(df)
    flags = result.filter(regex="^nom_")
    assert flags.shape[1] == df["reglib"].nunique()
    assert flags.sum(axis=1).eq(1).all()
    assert flags["nom_Guadeloupe"].sum() == 3
    pd.testing.assert_series_equal(result["region"], df["region"])


def test_sentinelles_unseen_region():
    """Une région absente de l'entraînement reçoit le code réservé aux inconnues."""
    df = pd.read_csv(DATA / "sentinelles_extrait.csv", comment="#", encoding="iso-8859-1")
    train = df[df["geo_name"] != "CORSE"]
    step = registry.create("preprocessing", "ordinal", columns="geo_name")
    result = step.fit(train).transform(df)
    assert result.loc[df["geo_name"] == "CORSE", "geo_name"].tolist() == [-1]
    assert result.loc[train.index, "geo_name"].ge(0).all()
    pd.testing.assert_series_equal(result["inc100"], df["inc100"])
