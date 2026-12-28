"""Routes HTTP de ml-service : format JSON (camelCase) et codes d'erreur."""

from types import SimpleNamespace

from mlflow.exceptions import MlflowException
from mlflow.protos.databricks_pb2 import ErrorCode

from epiveille_ml.api.routers import models as models_router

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


def test_models_lists_champion_and_challenger_versions(client, monkeypatch):
    name = "atelier-classification-random_forest"
    registered = SimpleNamespace(
        name=name,
        aliases={"champion": "2", "challenger": "3"},
    )
    versions = {
        "2": SimpleNamespace(name=name, version="2", run_id="run-2"),
        "3": SimpleNamespace(name=name, version="3", run_id="run-3"),
    }

    class FakeClient:
        def __init__(self, tracking_uri):
            pass

        def search_registered_models(self):
            return [registered]

        def get_model_version(self, model_name, version):
            return versions[version]

        def get_run(self, run_id):
            score = 0.91 if run_id == "run-2" else 0.96
            return SimpleNamespace(
                data=SimpleNamespace(
                    metrics={"accuracy": score},
                    tags={"family": "classification"},
                )
            )

    monkeypatch.setattr(models_router, "MlflowClient", FakeClient)
    response = client.get("/models")

    assert response.status_code == 200
    assert response.json() == [
        {
            "name": name,
            "kind": "classification",
            "championVersion": 2,
            "challengerVersion": 3,
            "metric": "accuracy",
            "championScore": 0.91,
            "challengerScore": 0.96,
        }
    ]


def test_promotion_sets_champion_and_preserves_challenger(client, monkeypatch):
    name = "atelier-classification-random_forest"
    aliases = {"challenger": "3"}
    model_version = SimpleNamespace(
        name=name,
        version="3",
        run_id="run-3",
        source="runs:/run-3/model",
        status="READY",
    )

    class FakeClient:
        def __init__(self, tracking_uri):
            pass

        def get_model_version(self, model_name, version):
            assert (model_name, version) == (name, "3")
            return model_version

        def get_registered_model(self, model_name):
            return SimpleNamespace(aliases=aliases)

        def get_run(self, run_id):
            return SimpleNamespace(data=SimpleNamespace(metrics={"accuracy": 0.96}, tags={}))

    monkeypatch.setattr(models_router, "MlflowClient", FakeClient)
    monkeypatch.setattr(
        models_router,
        "set_alias",
        lambda model_name, version, alias: aliases.__setitem__(alias, str(version)),
    )

    response = client.post(f"/models/{name}/promote", params={"version": 3})

    assert response.status_code == 200
    assert response.json()["version"] == 3
    assert response.json()["aliases"] == {"challenger": "3", "champion": "3"}
    assert aliases == {"challenger": "3", "champion": "3"}


def test_promotion_returns_not_found_for_unknown_version(client, monkeypatch):
    class FakeClient:
        def __init__(self, tracking_uri):
            pass

        def get_model_version(self, name, version):
            error = MlflowException(
                "unknown version",
                error_code=ErrorCode.RESOURCE_DOES_NOT_EXIST,
            )
            assert models_router.is_missing_resource(error), (
                error.error_code,
                type(error.error_code),
                error.get_http_status_code(),
            )
            raise error

    monkeypatch.setattr(models_router, "MlflowClient", FakeClient)

    response = client.post("/models/missing-model/promote", params={"version": 4})

    assert response.status_code == 404
    assert "missing-model v4" in response.json()["detail"]


def test_errors_have_a_detail_message(client, tmp_path, monkeypatch):
    monkeypatch.setattr("epiveille_ml.storage.files.storage_root", lambda: tmp_path)
    cases = [
        ({"params": {"n_estimators": 5}}, 422, "au moins 10"),
        ({"testSize": 0.9}, 422, "testSize : "),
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
