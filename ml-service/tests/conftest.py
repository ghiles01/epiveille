"""Outils partagés par les tests. pytest charge ce fichier automatiquement.

Les tests n'ont besoin ni de la base, ni de MLflow, ni de Prefect : ils tournent pareil
dans le conteneur (docker compose exec ml-service pytest) et sur GitHub.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pytest
from fastapi.testclient import TestClient

from epiveille_ml.api.main import app
from epiveille_ml.core.config import get_settings
from epiveille_ml.ml.supervised import train as train_module


@dataclass
class FakeTracking:
    """Remplace MLflow : garde les appels à log_run pour les vérifier."""

    calls: list[dict[str, Any]] = field(default_factory=list)

    def __call__(self, experiment: str, **kwargs: Any) -> str:
        self.calls.append({"experiment": experiment, **kwargs})
        return f"run-test-{len(self.calls)}"


@pytest.fixture
def tracking(monkeypatch: pytest.MonkeyPatch) -> FakeTracking:
    """À demander dans un test qui entraîne un modèle : aucun appel réel à MLflow."""
    fake = FakeTracking()
    monkeypatch.setattr(train_module, "log_run", fake)
    return fake


@pytest.fixture
def client(tracking: FakeTracking) -> TestClient:
    """L'API de ml-service, appelée sans serveur. MLflow est remplacé par FakeTracking."""
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def settings_env(monkeypatch: pytest.MonkeyPatch):
    """Permet de changer une variable d'environnement lue par get_settings()."""

    def set_env(name: str, value: str) -> None:
        monkeypatch.setenv(name, value)
        get_settings.cache_clear()

    yield set_env
    get_settings.cache_clear()
