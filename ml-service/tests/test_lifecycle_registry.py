"""Tests du registre MLflow, sans dépendance à un serveur MLflow."""

from types import SimpleNamespace

from epiveille_ml.lifecycle import registry


class FakeClient:
    def __init__(self):
        self.created = None
        self.aliases: dict[str, str] = {}
        self.model = SimpleNamespace(aliases=self.aliases)

    def create_model_version(self, name, source, run_id):
        self.created = {"name": name, "source": source, "run_id": run_id}
        return SimpleNamespace(version="7")

    def set_registered_model_alias(self, name, alias, version):
        self.aliases[alias] = version

    def get_registered_model(self, name):
        return self.model

    def get_model_version_by_alias(self, name, alias):
        return SimpleNamespace(to_dictionary=lambda: {"name": name, "version": self.aliases[alias]})


def test_register_model_creates_version_from_run_and_assigns_challenger(monkeypatch):
    fake = FakeClient()
    monkeypatch.setattr(registry, "MlflowClient", lambda tracking_uri: fake)

    version = registry.register_model("run-123", "atelier-classification-random_forest")

    assert version == 7
    assert fake.created == {
        "name": "atelier-classification-random_forest",
        "source": "runs:/run-123/model",
        "run_id": "run-123",
    }
    assert fake.aliases == {registry.CHALLENGER: "7"}


def test_champion_is_none_before_promotion_and_returns_details_afterward(monkeypatch):
    fake = FakeClient()
    monkeypatch.setattr(registry, "MlflowClient", lambda tracking_uri: fake)
    name = "atelier-classification-random_forest"

    assert registry.get_champion(name) is None

    registry.set_alias(name, 7, registry.CHAMPION)
    assert registry.get_champion(name) == {"name": name, "version": "7"}
    assert fake.aliases == {registry.CHAMPION: "7"}


def test_promotion_preserves_challenger_alias(monkeypatch):
    fake = FakeClient()
    monkeypatch.setattr(registry, "MlflowClient", lambda tracking_uri: fake)
    name = "atelier-classification-random_forest"
    registry.set_alias(name, 7, registry.CHALLENGER)

    registry.set_alias(name, 7, registry.CHAMPION)

    assert fake.aliases == {registry.CHALLENGER: "7", registry.CHAMPION: "7"}


def test_unavailable_mlflow_does_not_raise_during_registration(monkeypatch):
    def unavailable_client(tracking_uri):
        raise ConnectionError("MLflow is unreachable")

    monkeypatch.setattr(registry, "MlflowClient", unavailable_client)

    assert registry.register_model("run-123", "atelier-classification-random_forest") is None
