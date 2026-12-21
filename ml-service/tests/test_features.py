"""Création de variables calendaires, historiques et de rapports dans l'atelier."""

from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from epiveille_ml.core import registry
from epiveille_ml.core.errors import DataValidationError, InvalidParamsError
from epiveille_ml.data.connectors import odisse, sentinelles
from epiveille_ml.data.loader import read_table
from epiveille_ml.preprocessing.recipe import Recipe, RecipeStep

DATA = Path(__file__).parent / "data"


def test_date_parts():
    """Le mois est civil et la saison suit la semaine ISO, même au changement d'année."""
    df = pd.DataFrame({"jour": ["2021-01-01", "2026-04-06", "2026-04-13", None]})
    step = registry.create("preprocessing", "date_parts", column="jour")
    result = step.transform(df)
    assert result["week_of_year"].iloc[:3].tolist() == [53, 15, 16]
    assert "week" not in result
    assert result["month"].iloc[:3].tolist() == [1, 4, 4]
    assert result["season"].iloc[:3].tolist() == ["2020-2021", "2025-2026", "2026-2027"]
    assert result.iloc[3].isna().all()
    assert list(df) == ["jour"]


def test_odisse_dates():
    """Extrait les éléments des dates du fichier brut Odissé."""
    df = read_table(str(DATA / "odisse_extrait.csv"))
    step = registry.create("preprocessing", "date_parts", column="date_complet")
    result = step.fit(df).transform(df)
    assert result.loc[0, ["week_of_year", "month", "season"]].tolist() == [47, 11, "2026-2027"]


def test_date_parts_keeps_iso_week():
    """Conserve la semaine complète quand elle est déjà fournie par le connecteur."""
    df = pd.DataFrame({"jour": ["2025-12-29"], "week": ["2026-S01"]})
    step = registry.create("preprocessing", "date_parts", column="jour")
    result = step.transform(df)
    pd.testing.assert_series_equal(result["week"], df["week"])
    assert result["week_of_year"].iat[0] == 1


@pytest.mark.parametrize("value", ["2026-02-30", "invalide", 123, "today", "now"])
def test_invalid_date(value):
    """Une date incorrecte produit une erreur métier."""
    step = registry.create("preprocessing", "date_parts", column="jour")
    with pytest.raises(DataValidationError, match="jour"):
        step.transform(pd.DataFrame({"jour": [value]}))


def test_sentinelles_calendar_gaps():
    """La semaine précédente ne correspond pas toujours à la ligne précédente."""
    df = sentinelles.parse((DATA / "sentinelles_extrait.csv").read_bytes(), as_of=date(2026, 12, 2))
    step = registry.create("preprocessing", "lags", column="value")
    result = step.fit(df).transform(df).set_index(["region_code", "week"])
    assert result.loc[("84", "2026-S01"), "value_lag1"] == 762
    assert result.loc[("44", "2026-S47"), "value_lag1"] == 108
    assert pd.isna(result.loc[("84", "2026-S47"), "value_lag1"])


def test_odisse_grouping():
    """Sépare les régions, les indicateurs et les classes d'âge d'Odissé."""
    df = odisse.parse((DATA / "odisse_extrait.csv").read_bytes(), as_of=date(2026, 12, 2))
    step = registry.create(
        "preprocessing", "lags", column="value", group_by="region_code, indicator, age_group"
    )
    result = step.fit(df).transform(df)
    recent = result[(result["region_code"] == "84") & (result["week"] == "2026-S47")]
    assert recent.set_index("indicator")["value_lag1"].to_dict() == {
        "hospit_taux": 250,
        "sos_taux": 4300,
        "urgences_taux": 640,
    }


def test_recipe_history_and_order():
    """Rejoue l'historique appris sans dépendre de l'ordre ou modifier les entrées."""
    train = pd.DataFrame({"week": ["2020-S52", "2020-S53"], "region_code": "01", "x": [3, 6]})
    test = pd.DataFrame(
        {
            "week": ["2021-S02", "2021-S01", "2021-S01"],
            "region_code": ["01", "01", "02"],
            "x": [30, 9, 20],
        },
        index=[8, 2, 2],
    )
    original = test.copy()
    recipe = Recipe(
        [
            RecipeStep("lags", {"column": "x", "lags": "1, 2"}),
            RecipeStep("rolling_mean", {"column": "x"}),
        ]
    )
    result = recipe.fit(train).transform(test)
    assert result["x_lag1"].iloc[:2].tolist() == [9, 6]
    assert result["x_lag2"].iloc[:2].tolist() == [6, 3]
    assert result["x_rolling_mean_3"].iloc[:2].tolist() == [15, 6]
    assert result.iloc[2, -3:].isna().all()
    assert result.index.equals(test.index)
    pd.testing.assert_frame_equal(test, original)
    pd.testing.assert_frame_equal(result, recipe.transform(test))
    assert pd.isna(recipe.transform(test.iloc[:1])["x_lag1"].iat[0])


@pytest.mark.parametrize(
    "dates",
    [
        ["2026-01-05", "2026-01-14", "2026-01-26"],
        [202602, 202603, 202605],
        ["2026-S02", "2026-S03", "2026-S05"],
    ],
)
def test_time_column(dates):
    """Utilise une colonne personnalisée et exige des semaines consécutives."""
    df = pd.DataFrame({"date": dates, "zone": "A", "x": [10, 20, 50]})
    step = registry.create("preprocessing", "rolling_mean", column="x", group_by="zone", window=2)
    result = step.fit(df).transform(df)
    assert result["x_rolling_mean_2"].iat[1] == 15
    assert result["x_rolling_mean_2"].isna().tolist() == [True, False, True]


def test_missing_observation():
    """Une valeur manquante invalide la fenêtre de calcul."""
    df = pd.DataFrame({"week": [202601, 202602, 202603], "region_code": "01", "x": [1, None, 3]})
    step = registry.create("preprocessing", "rolling_mean", column="x")
    assert step.fit(df).transform(df)["x_rolling_mean_3"].isna().all()


def test_ratio():
    """La division par zéro et les valeurs manquantes donnent un rapport absent."""
    df = pd.DataFrame({"a": [1, 2, None, 4, 0], "b": [4, 0, 3, None, 2]})
    step = registry.create("preprocessing", "ratio", numerator="a", denominator="b", name="r")
    result = step.fit(df).transform(df)
    assert result["r"].dropna().tolist() == [0.25, 0]
    assert result["r"].isna().sum() == 3
    assert "r" not in df


@pytest.mark.parametrize("value", ["texte", float("inf")])
def test_invalid_ratio_input(value):
    """Un rapport exige des valeurs numériques sans infini."""
    step = registry.create("preprocessing", "ratio", numerator="a", denominator="b", name="r")
    with pytest.raises(DataValidationError, match="colonne a"):
        step.transform(pd.DataFrame({"a": [value], "b": [2]}))


def test_refit_history():
    """Un nouvel apprentissage ne conserve aucune observation du précédent."""
    step = registry.create("preprocessing", "lags", column="x", lags="1")
    df = pd.DataFrame({"week": [202601, 202602], "region_code": "01", "x": [1, 2]})
    step.fit(df)
    step.fit(df.iloc[1:])
    assert pd.isna(step.transform(df.iloc[1:])["x_lag1"].iat[0])


@pytest.mark.parametrize("lags", ["0", "-1", "1,1", "1,", "1.5", "a"])
def test_invalid_offsets(lags):
    """Interdit les valeurs futures et les décalages ambigus."""
    with pytest.raises(InvalidParamsError):
        registry.create("preprocessing", "lags", column="x", lags=lags)


@pytest.mark.parametrize("week", ["2026-S99", "invalide", None])
def test_invalid_week(week):
    """Une semaine absente ou invalide ne doit pas servir de clé temporelle."""
    step = registry.create("preprocessing", "lags", column="x")
    with pytest.raises(DataValidationError, match="week"):
        step.fit(pd.DataFrame({"week": [week], "region_code": ["01"], "x": [1]}))


@pytest.mark.parametrize("key", ["lags", "rolling_mean"])
def test_ambiguous_group(key):
    """Refuse plusieurs observations par semaine pour le même groupe."""
    df = pd.DataFrame({"week": ["2026-S02"] * 2, "region_code": "01", "x": [1, 2]})
    step = registry.create("preprocessing", key, column="x")
    with pytest.raises(RuntimeError, match="fit"):
        step.transform(df)
    with pytest.raises(DataValidationError, match="groupe"):
        step.fit(df)


@pytest.mark.parametrize(
    "key, params, existing",
    [
        ("date_parts", {"column": "jour"}, "week_of_year"),
        ("lags", {"column": "x"}, "x_lag1"),
        ("rolling_mean", {"column": "x"}, "x_rolling_mean_3"),
        ("ratio", {"numerator": "x", "denominator": "x", "name": "r"}, "r"),
    ],
)
def test_column_collision(key, params, existing):
    """Aucune étape ne doit écraser une colonne existante."""
    df = pd.DataFrame({"jour": ["2026-01-01"], "region_code": "01", "x": [4], existing: [5]})
    step = registry.create("preprocessing", key, **params)
    with pytest.raises(DataValidationError, match="existe déjà"):
        step.fit(df).transform(df)


@pytest.mark.parametrize("key, option", [("lags", "lags"), ("rolling_mean", "window")])
def test_original_parameters(key, option):
    """Conserve les paramètres du registre d'origine."""
    info = registry.get("preprocessing", key)
    assert [param.name for param in info.params] == ["column", option, "group_by"]
    assert info.params[-1].default == "region_code"


def test_date_parts_before_lags():
    """Le numéro de semaine ajouté par date_parts ne masque pas la date complète."""
    df = pd.DataFrame({"releve": ["2025-12-22", "2025-12-29"], "region_code": "01", "x": [3, 5]})
    recipe = Recipe(
        [RecipeStep("date_parts", {"column": "releve"}), RecipeStep("lags", {"column": "x"})]
    )
    assert recipe.fit(df).transform(df)["x_lag1"].iat[1] == 3


def test_week_priority():
    """Privilégie la semaine d'observation sur une date de publication identique."""
    df = pd.DataFrame(
        {"semaine": [202601, 202602], "date": "2026-02-01", "region_code": "01", "x": [4, 9]}
    )
    step = registry.create("preprocessing", "lags", column="x")
    assert step.fit(df).transform(df)["x_lag1"].iat[1] == 4


def test_ambiguous_dates():
    """Refuse de choisir arbitrairement entre deux dates sans nom conventionnel."""
    df = pd.DataFrame(
        {"debut": ["2026-01-01"], "fin": ["2026-02-01"], "region_code": "01", "x": [2]}
    )
    step = registry.create("preprocessing", "lags", column="x")
    with pytest.raises(DataValidationError, match="ambiguë"):
        step.fit(df)
