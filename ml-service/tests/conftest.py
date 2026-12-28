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
    monkeypatch.setattr(train_module, "register_model", lambda *args: None)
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


@pytest.fixture(scope="session")
def db_engine():
    """Connexion à une vraie base PostgreSQL, avec les migrations appliquées.

    Les tests qui la demandent sont sautés si la base ne répond pas. Ils tournent dans le
    conteneur (docker compose exec ml-service pytest) et sur GitHub (base de test).
    """
    from alembic import command
    from alembic.config import Config
    from sqlalchemy import create_engine, text

    engine = create_engine(get_settings().database_url, connect_args={"connect_timeout": 3})
    try:
        with engine.connect() as connection:
            connection.execute(text("select 1"))
    except Exception as error:  # base absente : on saute, on ne plante pas
        pytest.skip(f"Base de données injoignable : {type(error).__name__}")
    command.upgrade(Config("alembic.ini"), "head")
    yield engine
    engine.dispose()


@pytest.fixture
def db_session(db_engine):
    """Une session dont tout est annulé à la fin du test : la base reste propre."""
    from sqlalchemy.orm import Session

    connection = db_engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection, join_transaction_mode="create_savepoint")
    yield session
    session.close()
    transaction.rollback()
    connection.close()
