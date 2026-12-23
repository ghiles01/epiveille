"""Exploration HTTP d'un jeu importé et relecture de la version demandée."""

from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from epiveille_ml.data.connectors import sentinelles
from epiveille_ml.storage import files

DATA = Path(__file__).parent / "data"


@pytest.fixture(autouse=True)
def temporary_storage(tmp_path, monkeypatch):
    """Isole les versions de test du stockage de l'application."""
    monkeypatch.setattr(files, "storage_root", lambda: tmp_path)


def test_odisse_upload_then_profile(client):
    """Retrouve les statistiques de l'import initial même après une nouvelle version."""
    path = DATA / "odisse_extrait.csv"
    upload = client.post("/datasets", files={"file": (path.name, path.read_bytes())})
    assert upload.status_code == 201
    dataset = upload.json()
    dataset_id = dataset["id"]
    version = dataset["latestVersion"]
    files.save_dataset(pd.DataFrame({"x": [1]}), dataset_id, version + 1)

    response = client.get(f"/datasets/{dataset_id}/versions/{version}/profile")
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"profile", "statistics", "warnings"}
    profile = body["profile"]
    assert profile["rowCount"] == 13
    assert profile["columnCount"] == len(profile["columns"]) == 8
    assert profile["missingCount"] == 7
    assert profile["missingPercentage"] == 6.731
    columns = {column["name"]: column for column in profile["columns"]}
    assert columns["region"]["type"] == "text"
    assert columns["taux_actes_grippe_sos"]["missingCount"] == 6
    assert body["statistics"]["taux_passages_grippe_sau"]["mean"] == 943.913
    assert body["statistics"]["taux_actes_grippe_sos"]["count"] == 7
    assert len(body["warnings"]) == 1
    warning = body["warnings"][0]
    assert warning["type"] == "highMissing"
    assert warning["column"] == "taux_actes_grippe_sos"
    assert warning["percentage"] == 46.154
    assert "duplicateOf" not in warning


def test_sentinelles_profile(client):
    """Vérifie les fréquences hebdomadaires et l'incidence sur l'extrait Sentinelles."""
    path = DATA / "sentinelles_extrait.csv"
    df = sentinelles.parse(path.read_bytes(), as_of=date(2026, 12, 2))
    files.save_dataset(df, 4, 2)
    response = client.get("/datasets/4/versions/2/profile")
    assert response.status_code == 200
    body = response.json()
    assert body["profile"]["rowCount"] == 8
    assert body["profile"]["missingCount"] == 0
    assert body["statistics"]["value"]["max"] == 762
    weeks = body["statistics"]["week"]
    assert weeks["mode"] == ["2026-S47"]
    assert {"value": "2026-S47", "count": 5, "percentage": 62.5} in weeks["frequencies"]
    assert any(w["type"] == "constant" and w["column"] == "indicator" for w in body["warnings"])


def test_profile_null_and_duplicates(client):
    """Conserve les valeurs nulles explicites et le nom de la colonne dupliquée."""
    df = pd.DataFrame({"x": [1, None], "copie": [1, None], "actif": [True, False]})
    files.save_dataset(df, 1, 1)
    response = client.get("/datasets/1/versions/1/profile")
    assert response.status_code == 200
    body = response.json()
    assert body["statistics"]["x"]["std"] is None
    assert body["statistics"]["actif"]["type"] == "boolean"
    duplicate = next(w for w in body["warnings"] if w["type"] == "duplicate")
    assert duplicate["column"] == "copie"
    assert duplicate["duplicateOf"] == "x"


@pytest.mark.parametrize(
    ("dataset_id", "version", "status"),
    [(1, 2, 404), (2, 1, 404), (0, 1, 422), (1, -1, 422), ("abc", 1, 422)],
)
def test_profile_errors(client, dataset_id, version, status):
    """Distingue les références absentes des paramètres invalides."""
    files.save_dataset(pd.DataFrame({"x": [1]}), 1, 1)
    response = client.get(f"/datasets/{dataset_id}/versions/{version}/profile")
    assert response.status_code == status
    assert response.json()["detail"]
