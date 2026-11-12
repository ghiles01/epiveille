"""Suivi MLflow (lifecycle/tracking.py) : vrai enregistrement dans une base temporaire."""

import time

import pytest
from sklearn.ensemble import RandomForestClassifier

from epiveille_ml.data.demo import load_demo
from epiveille_ml.lifecycle.tracking import log_run


def test_unreachable_server_does_not_block(settings_env):
    settings_env("MLFLOW_TRACKING_URI", "http://127.0.0.1:9")  # port où rien n'écoute
    started = time.perf_counter()
    assert log_run("essai", params={}, metrics={"accuracy": 1.0}) is None
    assert time.perf_counter() - started < 5


@pytest.mark.slow
def test_model_is_saved_and_reloaded(settings_env, tmp_path, monkeypatch):
    """Enregistre une vraie forêt dans MLflow (base SQLite temporaire) et la recharge.

    Vérifie aussi le format de sauvegarde sûr (skops) et sa liste TRUSTED_SKOPS_TYPES.
    """
    import mlflow

    monkeypatch.chdir(tmp_path)  # MLflow range les fichiers des modèles dans ./mlruns
    uri = f"sqlite:///{tmp_path / 'mlflow.db'}"
    settings_env("MLFLOW_TRACKING_URI", uri)

    table = load_demo("demo:breast_cancer")
    X, y = table.drop(columns=["diagnostic"]), table["diagnostic"]
    model = RandomForestClassifier(n_estimators=5, random_state=0).fit(X, y)

    run_id = log_run(
        "essai",
        params={"n_estimators": 5},
        metrics={"accuracy": 0.9},
        tags={"dataset": "demo:breast_cancer"},
        model=model,
        sample=X.head(3),
    )

    assert run_id is not None
    mlflow.set_tracking_uri(uri)
    run = mlflow.get_run(run_id)
    assert run.data.params["n_estimators"] == "5"
    assert run.data.tags["dataset"] == "demo:breast_cancer"
    reloaded = mlflow.sklearn.load_model(f"runs:/{run_id}/model")
    assert list(reloaded.predict(X.head(3))) == list(model.predict(X.head(3)))
