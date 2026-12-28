"""Entraînement supervisé de bout en bout (ml/supervised/train.py), sans MLflow."""

import pandas as pd
import pytest

from epiveille_ml.core.errors import DataValidationError
from epiveille_ml.ml.supervised import train as train_module
from epiveille_ml.ml.supervised.train import TOP_FEATURES, train
from epiveille_ml.preprocessing.splitting import split
from epiveille_ml.storage import files

# Peu d'arbres : les tests restent rapides.
FAST = {"n_estimators": 20}


def test_classification_on_demo_dataset(tracking):
    outcome = train(
        "classification",
        "random_forest",
        "demo:breast_cancer",
        "diagnostic",
        params=FAST,
        requested_by="user@epiveille.local",
    )

    metrics = outcome.evaluation.metrics
    assert set(metrics) == {"accuracy", "precision", "recall", "f1", "roc_auc"}
    assert metrics["accuracy"] > 0.9
    assert outcome.evaluation.labels == ["bénigne", "maligne"]
    matrix = outcome.evaluation.confusion_matrix
    assert sum(map(sum, matrix)) == outcome.test_rows
    assert outcome.train_rows + outcome.test_rows == 569

    importances = [value for _, value in outcome.feature_importances]
    assert 0 < len(importances) <= TOP_FEATURES
    assert importances == sorted(importances, reverse=True)

    # Ce qui part dans MLflow : réglages complets, mesures et contexte.
    assert outcome.run_id == "run-test-1"
    call = tracking.calls[0]
    assert call["experiment"] == "atelier-classification"
    assert call["params"]["n_estimators"] == 20
    assert call["params"]["max_depth"] is None
    assert call["tags"]["requested_by"] == "user@epiveille.local"
    assert call["tags"]["dataset"] == "demo:breast_cancer"
    assert call["model"] is not None


def test_regression_on_demo_dataset(tracking):
    outcome = train("regression", "random_forest", "demo:diabetes", "progression", params=FAST)
    assert set(outcome.evaluation.metrics) == {"mae", "rmse", "r2"}
    assert outcome.evaluation.metrics["r2"] > 0.2
    assert outcome.evaluation.confusion_matrix == []


def test_training_is_reproducible(tracking):
    first = train("classification", "random_forest", "demo:breast_cancer", "diagnostic", FAST)
    second = train("classification", "random_forest", "demo:breast_cancer", "diagnostic", FAST)
    assert first.evaluation.metrics == second.evaluation.metrics


def test_training_registers_only_runs_recorded_in_mlflow(tracking, monkeypatch):
    registered = []
    monkeypatch.setattr(
        train_module, "register_model", lambda run_id, name: registered.append((run_id, name))
    )

    outcome = train("classification", "random_forest", "demo:breast_cancer", "diagnostic", FAST)

    assert registered == [("run-test-1", "atelier-classification-random_forest")]
    assert outcome.run_id == "run-test-1"

    monkeypatch.setattr(train_module, "log_run", lambda *args, **kwargs: None)
    registered.clear()
    local_outcome = train(
        "classification", "random_forest", "demo:breast_cancer", "diagnostic", FAST
    )

    assert local_outcome.run_id is None
    assert registered == []


def test_registry_unavailability_does_not_stop_training(tracking, monkeypatch):
    from epiveille_ml.lifecycle import registry

    def unavailable_client(tracking_uri):
        raise ConnectionError("MLflow is unreachable")

    monkeypatch.setattr(train_module, "register_model", registry.register_model)
    monkeypatch.setattr(registry, "MlflowClient", unavailable_client)

    outcome = train("classification", "random_forest", "demo:breast_cancer", "diagnostic", FAST)

    assert outcome.run_id == "run-test-1"


@pytest.mark.parametrize(
    ("family", "dataset", "target", "message"),
    [
        ("classification", "demo:breast_cancer", "age", "introuvable"),
        ("regression", "demo:breast_cancer", "diagnostic", "numérique"),
        ("classification", "demo:diabetes", "progression", "régression"),
        ("clustering", "demo:diabetes", "progression", "non supervisée"),
    ],
)
def test_wrong_target_or_task_is_explained(tracking, family, dataset, target, message):
    with pytest.raises(DataValidationError, match=message):
        train(family, "random_forest", dataset, target, FAST)
    assert tracking.calls == []


@pytest.mark.parametrize(
    ("column", "message"),
    [
        (["oui", "non"] * 50, "non numériques"),
        ([1.0, None] * 50, "manquantes"),
    ],
)
def test_data_needing_preprocessing_is_refused(tracking, monkeypatch, column, message):
    table = pd.DataFrame({"x": range(100), "y": [0, 1] * 50, "z": column})
    monkeypatch.setattr(train_module, "load_dataset", lambda ref: table)
    with pytest.raises(DataValidationError, match=message):
        train("classification", "random_forest", "demo:test", "y", FAST)


def test_training_on_imported_dataset(tracking, tmp_path, monkeypatch):
    """L'entraînement charge le tableau importé à partir de sa référence."""
    monkeypatch.setattr(files, "storage_root", lambda: tmp_path)
    table = pd.DataFrame({"x": range(100), "y": [0, 1] * 50})
    files.save_dataset(table, 12, 1)
    outcome = train("classification", "random_forest", "ds:12", "y", FAST)
    assert outcome.train_rows + outcome.test_rows == len(table)
    assert tracking.calls[0]["tags"]["dataset"] == "ds:12"


def test_stratified_split_keeps_class_proportions():
    table = pd.DataFrame({"x": range(100), "y": ["a"] * 80 + ["b"] * 20})
    train_part, test_part = split(table, "y", method="stratified", test_size=0.25)
    assert len(test_part) == 25
    assert (test_part["y"] == "b").sum() == 5


def test_temporal_split_keeps_latest_weeks_for_testing():
    """Les deux dernières semaines sur dix sont réservées au test."""
    table = pd.DataFrame({"week": range(202601, 202611), "y": range(10)})
    train_part, test_part = split(table, "y", method="temporal", time_column="week")
    assert train_part["week"].max() == 202608
    assert test_part["week"].tolist() == [202609, 202610]
