"""Routes HTTP de ml-service : format JSON (camelCase) et codes d'erreur."""

BREAST_CANCER = {
    "family": "classification",
    "algorithm": "random_forest",
    "dataset": "demo:breast_cancer",
    "target": "diagnostic",
    "params": {"n_estimators": 20},
}


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_algorithms_are_listed_in_camel_case(client):
    response = client.get("/algorithms", params={"family": "classification"})
    assert response.status_code == 200
    forest = next(a for a in response.json() if a["key"] == "random_forest")
    assert forest["implemented"] is True
    assert {"name", "type", "defaultValue", "label", "min", "max", "choices", "help"} == set(
        forest["params"][0]
    )


def test_unknown_family_is_refused_with_a_readable_message(client):
    response = client.get("/algorithms", params={"family": "astrologie"})
    assert response.status_code == 422
    assert response.json()["detail"].startswith("family : ")


def test_demo_datasets(client):
    response = client.get("/training/datasets")
    assert response.status_code == 200
    refs = {dataset["ref"]: dataset for dataset in response.json()}
    assert refs["demo:breast_cancer"]["rows"] == 569
    assert refs["demo:diabetes"]["task"] == "regression"


def test_training_returns_metrics(client, tracking):
    response = client.post("/training", json={**BREAST_CANCER, "requestedBy": "expert@test"})
    assert response.status_code == 200
    body = response.json()
    assert body["runId"] == "run-test-1"
    assert body["trackingWarning"] is None
    assert body["trainRows"] + body["testRows"] == 569
    assert body["metrics"]["accuracy"] > 0.9
    assert len(body["confusionMatrix"]) == 2
    assert {"feature", "importance"} == set(body["featureImportances"][0])
    assert tracking.calls[0]["tags"]["requested_by"] == "expert@test"


def test_training_without_mlflow_says_so(client, tracking, monkeypatch):
    from epiveille_ml.ml.supervised import train as train_module

    monkeypatch.setattr(train_module, "log_run", lambda *args, **kwargs: None)
    body = client.post("/training", json=BREAST_CANCER).json()
    assert body["runId"] is None
    assert "MLflow" in body["trackingWarning"]


def test_errors_have_a_detail_message(client, tmp_path, monkeypatch):
    monkeypatch.setattr("epiveille_ml.storage.files.storage_root", lambda: tmp_path)
    cases = [
        ({"params": {"n_estimators": 5}}, 422, "au moins 10"),
        ({"testSize": 0.9}, 422, "testSize : "),
        ({"algorithm": "svm", "params": {}}, 501, "lot 2"),
        ({"algorithm": "svm"}, 422, "Réglages inconnus"),
        ({"algorithm": "xgboost"}, 404, "Algorithme inconnu"),
        ({"dataset": "demo:titanic"}, 404, "Jeu de démonstration inconnu"),
        ({"dataset": "ds:3"}, 404, "Jeu de données 3 introuvable"),
    ]
    for change, status, message in cases:
        response = client.post("/training", json={**BREAST_CANCER, **change})
        assert response.status_code == status, change
        detail = response.json()["detail"]
        assert isinstance(detail, str), change
        assert message in detail, change
