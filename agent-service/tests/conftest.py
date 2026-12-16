"""Outils communs aux tests."""

import pytest
from fastapi.testclient import TestClient

from epiveille_agents.api import main
from epiveille_agents.config import Settings, get_settings

TOKEN = "jeton-de-test"


@pytest.fixture
def client():
    main.app.dependency_overrides[get_settings] = lambda: Settings(internal_api_token=TOKEN)
    yield TestClient(main.app)
    main.app.dependency_overrides.clear()
