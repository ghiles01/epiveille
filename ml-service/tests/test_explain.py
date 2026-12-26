"""Explications d'un modèle de l'atelier : POST /explain et les méthodes de explain/. (T7)

On entraîne d'abord avec POST /training (MLflow remplacé par la fixture tracking), puis on
explique le modèle avec son modelId. Sans base ni MLflow.
"""

import pandas as pd
import pytest

from epiveille_ml.ml.supervised import store
from epiveille_ml.ml.supervised import train as train_module

BREAST_CANCER = {
    "family": "classification",
    "algorithm": "random_forest",
    "dataset": "demo:breast_cancer",
    "target": "diagnostic",
    "params": {"n_estimators": 20},
}
DIABETES = {
    "family": "regression",
    "algorithm": "ridge",
    "dataset": "demo:diabetes",
    "target": "progression",
}


@pytest.fixture(autouse=True)
def empty_store():
    store.forget_all()
    yield
    store.forget_all()


def _train(client, body=BREAST_CANCER):
    response = client.post("/training", json=body)
    assert response.status_code == 200, response.json()
    return response.json()


def _explain(client, model_id, method, params=None, rows=10):
    return client.post(
        "/explain",
        json={"modelId": model_id, "method": method, "params": params or {}, "rows": rows},
    )


def test_training_gives_a_model_id_to_explain(client):
    body = _train(client)
    assert body["modelId"] == body["runId"] == "run-test-1"
    assert body["recipeSteps"] == 0


def test_shap_with_treeshap_on_a_forest(client):
    model_id = _train(client)["modelId"]
    response = _explain(client, model_id, "shap", rows=8)
    assert response.status_code == 200, response.json()
    body = response.json()
    assert body["rows"] == 8
    assert len(body["sample"]) == len(body["actual"]) == 8
    assert len(body["features"]) == 30

    result = body["result"]
    assert result["algorithm"] == "tree"
    assert "maligne" in result["output"]
    shares = [item["meanAbsShap"] for item in result["global"]]
    assert len(shares) == 30 and shares == sorted(shares, reverse=True)
    first = result["rows"][0]
    assert first["explainedClass"] == "maligne"
    assert 0 < len(first["contributions"]) <= 10
    assert {"feature", "shap", "value"} == set(first["contributions"][0])
    assert result["interactions"] and len(result["interactions"][0]["features"]) == 2


def test_shap_values_add_up_to_the_prediction(client):
    """Propriété de SHAP : valeur de base + somme des contributions = probabilité prédite."""
    model_id = _train(client)["modelId"]
    result = _explain(client, model_id, "shap", {"interactions": False}, rows=3).json()
    trained = store.get(model_id)
    proba = trained.model.predict_proba(trained.X_test.head(3))[:, 1]

    import shap

    full = shap.TreeExplainer(trained.model)(trained.X_test.head(3)).values[:, :, 1].sum(axis=1)
    for position, row in enumerate(result["result"]["rows"]):
        assert row["baseValue"] + full[position] == pytest.approx(proba[position], abs=1e-6)


def test_shap_by_permutation_for_other_models(client):
    model_id = _train(client, DIABETES)["modelId"]
    result = _explain(client, model_id, "shap", rows=5).json()["result"]
    assert result["algorithm"] == "permutation"
    assert result["output"] == "valeur prédite"
    assert result["interactions"] is None
    assert "arbres" in result["note"]


def test_permutation_importance_works_for_every_model(client):
    model_id = _train(client, DIABETES)["modelId"]
    result = _explain(client, model_id, "importance", {"method": "permutation"}, 50).json()
    importances = [item["importance"] for item in result["result"]["importances"]]
    assert len(importances) == 10
    assert importances == sorted(importances, reverse=True)


def test_builtin_importance_needs_a_tree_model(client):
    model_id = _train(client, DIABETES)["modelId"]
    response = _explain(client, model_id, "importance", {"method": "builtin"})
    assert response.status_code == 422
    assert "permutation" in response.json()["detail"]


def test_counterfactuals_change_the_prediction(client):
    model_id = _train(client)["modelId"]
    body = _explain(client, model_id, "dice", {"n_counterfactuals": 2}, rows=3).json()
    trained = store.get(model_id)
    rows = body["result"]["rows"]
    assert len(rows) == 3
    found = [row for row in rows if row["counterfactuals"]]
    assert found, "aucun contrefactuel trouvé"
    for row in found:
        original = trained.X_test.iloc[row["position"]].copy()
        for scenario in row["counterfactuals"]:
            assert scenario["prediction"] != row["prediction"]
            changed = original.copy()
            for change in scenario["changes"]:
                assert change["from"] != change["to"]
                changed[change["feature"]] = change["to"]
            # Le scénario donne bien l'autre classe quand on le rejoue.
            replay = trained.model.predict(pd.DataFrame([changed]))[0]
            assert str(replay) == scenario["prediction"]


def test_counterfactuals_respect_immutable_features(client):
    model_id = _train(client)["modelId"]
    frozen = "mean radius,worst radius"
    body = _explain(client, model_id, "dice", {"immutable": frozen}, rows=2).json()
    for row in body["result"]["rows"]:
        for scenario in row["counterfactuals"]:
            assert not {c["feature"] for c in scenario["changes"]} & set(frozen.split(","))


@pytest.mark.parametrize(
    ("model", "method", "params", "status", "message"),
    [
        ("local-inconnu", "shap", {}, 404, "Relancez l'entraînement"),
        (None, "lime", {}, 404, "Algorithme inconnu"),
        (None, "shap", {"profondeur": 3}, 422, "Réglages inconnus"),
        (None, "ale", {}, 501, "lot 2"),
        (None, "dice", {"immutable": "taille"}, 422, "taille"),
    ],
)
def test_explain_errors_are_readable(client, model, method, params, status, message):
    model_id = model or _train(client)["modelId"]
    response = _explain(client, model_id, method, params)
    assert response.status_code == status, response.json()
    assert message in response.json()["detail"]


def test_counterfactuals_are_for_classification(client):
    model_id = _train(client, DIABETES)["modelId"]
    response = _explain(client, model_id, "dice")
    assert response.status_code == 422
    assert "classification" in response.json()["detail"]


def test_without_mlflow_the_model_is_kept_locally(client, monkeypatch):
    monkeypatch.setattr(train_module, "log_run", lambda *args, **kwargs: None)
    body = _train(client)
    assert body["runId"] is None
    assert body["modelId"].startswith("local-")
    assert _explain(client, body["modelId"], "importance", {"method": "builtin"}).status_code == 200


def test_only_the_last_models_are_kept(client, monkeypatch):
    monkeypatch.setattr(store, "MAX_MODELS", 2)
    ids = [_train(client)["modelId"] for _ in range(3)]
    monkeypatch.setattr(
        store,
        "_reload_from_mlflow",
        lambda run_id: (_ for _ in ()).throw(
            store.NotFoundError(f"Modèle {run_id} introuvable dans MLflow.")
        ),
    )
    assert _explain(client, ids[0], "importance", {"method": "builtin"}).status_code == 404
    assert _explain(client, ids[2], "importance", {"method": "builtin"}).status_code == 200


# --- Recette de prétraitement (T6) appliquée pendant l'entraînement ---------------------


def _patients(n: int = 120) -> pd.DataFrame:
    import numpy as np

    rng = np.random.default_rng(0)
    age = rng.integers(20, 90, n).astype(float)
    age[::10] = np.nan  # des trous à remplir
    sex = rng.choice(["F", "M"], n)
    fever = rng.normal(38, 1, n)
    risk = (np.nan_to_num(age, nan=50) > 60) | (fever > 39)
    return pd.DataFrame(
        {"age": age, "sexe": sex, "fievre": fever, "hospitalise": np.where(risk, "oui", "non")}
    )


RECIPE = {
    "steps": [
        {"key": "impute", "params": {"strategy": "median", "columns": "age"}},
        {"key": "one_hot", "params": {"columns": "sexe"}},
    ]
}


def test_training_applies_the_recipe_learned_on_train_only(client, monkeypatch):
    table = _patients()
    monkeypatch.setattr(train_module, "load_dataset", lambda ref: table.copy())
    body = {
        "family": "classification",
        "algorithm": "logistic_regression",
        "dataset": "ds:1",
        "target": "hospitalise",
        "recipe": RECIPE,
    }
    result = _train(client, body)
    assert result["recipeSteps"] == 2
    assert result["metrics"]["accuracy"] > 0.7

    trained = store.get(result["modelId"])
    assert "sexe" not in trained.X_train.columns
    assert not trained.X_train.isna().any().any() and not trained.X_test.isna().any().any()
    # La médiane qui remplit le test vient de l'entraînement, pas du test.
    train_rows = trained.X_train.index
    median = table.loc[train_rows, "age"].median()
    filled = trained.X_test.loc[table.loc[trained.X_test.index, "age"].isna(), "age"]
    assert (filled == median).all()

    explanation = _explain(client, result["modelId"], "shap", rows=5).json()
    assert explanation["features"] == list(trained.X_train.columns)


def test_without_recipe_text_columns_are_explained(client, monkeypatch):
    monkeypatch.setattr(train_module, "load_dataset", lambda ref: _patients())
    body = {
        "family": "classification",
        "algorithm": "logistic_regression",
        "dataset": "ds:1",
        "target": "hospitalise",
    }
    response = client.post("/training", json=body)
    assert response.status_code == 422
    assert "recette" in response.json()["detail"]


def test_recipe_that_removes_the_target_is_refused(client, monkeypatch):
    monkeypatch.setattr(train_module, "load_dataset", lambda ref: _patients())
    body = {
        "family": "classification",
        "algorithm": "logistic_regression",
        "dataset": "ds:1",
        "target": "hospitalise",
        "recipe": {
            "steps": [*RECIPE["steps"], {"key": "one_hot", "params": {"columns": "hospitalise"}}]
        },
    }
    response = client.post("/training", json=body)
    assert response.status_code == 422
    assert "cible" in response.json()["detail"]


def test_recipe_is_saved_with_the_run(client, tracking, monkeypatch):
    monkeypatch.setattr(train_module, "load_dataset", lambda ref: _patients())
    body = {
        "family": "classification",
        "algorithm": "decision_tree",
        "dataset": "ds:1",
        "target": "hospitalise",
        "recipe": RECIPE,
    }
    _train(client, body)
    call = tracking.calls[0]
    import json

    assert json.loads(call["tags"]["recipe"]) == RECIPE
    assert call["params"]["recipe_steps"] == 2


@pytest.mark.slow
def test_model_is_reloaded_from_mlflow_after_a_restart(settings_env, tmp_path, monkeypatch):
    """Vrai MLflow (SQLite temporaire) : on entraîne avec une recette, on « redémarre »
    (mémoire vidée), et l'explication marche encore, sur les mêmes lignes."""
    from epiveille_ml.lifecycle import tracking
    from epiveille_ml.ml.supervised.train import train

    monkeypatch.chdir(tmp_path)  # MLflow range les fichiers des modèles dans ./mlruns
    settings_env("MLFLOW_TRACKING_URI", f"sqlite:///{tmp_path / 'mlflow.db'}")
    monkeypatch.setattr(train_module, "log_run", tracking.log_run)
    monkeypatch.setattr(train_module, "load_dataset", lambda ref: _patients())

    outcome = train(
        "classification", "svm", "ds:1", "hospitalise", params={}, recipe=RECIPE, seed=7
    )
    assert outcome.run_id is not None and outcome.model_id == outcome.run_id
    before = store.get(outcome.model_id)

    store.forget_all()
    after = store.get(outcome.model_id)
    assert after is not before
    pd.testing.assert_frame_equal(after.X_test, before.X_test)
    assert list(after.model.predict(after.X_test)) == list(before.model.predict(before.X_test))
    assert after.recipe == RECIPE
