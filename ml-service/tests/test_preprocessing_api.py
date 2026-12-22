"""Aperçus HTTP de recettes temporaires sur des jeux de données versionnés."""

from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from epiveille_ml.data.connectors import sentinelles
from epiveille_ml.data.loader import read_table
from epiveille_ml.storage import files

DATA = Path(__file__).parent / "data"
URL = "/preprocessing/preview"
BODY = {"datasetId": 1, "version": 1, "recipe": {"steps": []}}


@pytest.fixture(autouse=True)
def temporary_storage(tmp_path, monkeypatch):
    """Chaque test dispose de son propre stockage Parquet."""
    monkeypatch.setattr(files, "storage_root", lambda: tmp_path)


def test_empty_recipe(client):
    """Une recette vide préserve les valeurs et limite par défaut l'affichage à 20 lignes."""
    df = pd.DataFrame({"n": range(25), "actif": [True] * 25, "code": ["01"] * 25})
    files.save_dataset(df, 1, 1)
    response = client.post(URL, json=BODY)
    assert response.status_code == 200
    result = response.json()
    assert result["before"] == result["after"]
    table = result["before"]
    assert table["rowCount"] == 25
    assert table["columnCount"] == 3
    assert table["columns"] == ["n", "actif", "code"]
    assert len(table["rows"]) == 20
    assert table["rows"][0] == [0, True, "01"]
    assert table["rows"][0][1] is True


def test_preview_is_temporary(client):
    """La limite ne change pas la médiane et aucune transformation n'est enregistrée."""
    df = pd.DataFrame({"age": [None, 10, 30, 50], "ville": ["A", "B", "A", "B"]})
    files.save_dataset(df, 1, 1)
    files.save_dataset(pd.DataFrame({"age": [None, 90]}), 1, 2)
    recipe = {
        "steps": [
            {"key": "impute", "params": {"columns": "age", "strategy": "median"}},
            {"key": "scale", "params": {"columns": "age", "method": "minmax"}},
            {"key": "one_hot", "params": {"columns": "ville"}},
        ]
    }
    response = client.post(URL, json={**BODY, "recipe": recipe, "rows": 1})
    assert response.status_code == 200
    result = response.json()
    assert result["before"]["rows"] == [[None, "A"]]
    assert result["before"]["missingCount"] == 1
    assert result["after"]["columns"] == ["age", "ville_A", "ville_B"]
    assert result["after"]["rows"] == [[0.5, 1, 0]]
    assert result["after"]["missingCount"] == 0
    assert result["after"]["rowCount"] == 4
    pd.testing.assert_frame_equal(files.load_dataset(1, 1), df)
    assert not files.dataset_path(1, 3).exists()
    second = client.post(URL, json={**BODY, "rows": 1})
    assert second.json()["after"] == result["before"]


def test_odisse(client):
    """Impute les six taux SOS absents de l'extrait Odissé."""
    df = read_table(str(DATA / "odisse_extrait.csv"))
    files.save_dataset(df, 1, 1)
    name = "taux_actes_grippe_sos"
    recipe = {"steps": [{"key": "impute", "params": {"columns": name}}]}
    response = client.post(URL, json={**BODY, "recipe": recipe})
    assert response.status_code == 200
    before = response.json()["before"]
    after = response.json()["after"]
    assert before["missingCount"] == 7
    assert after["missingCount"] == 1
    assert after["rows"][0][after["columns"].index(name)] == 4300
    assert after["rows"][0][after["columns"].index("region")] == "01"


def test_sentinelles(client):
    """La version 2 de Sentinelles est lue même si la version 1 est absente."""
    raw = (DATA / "sentinelles_extrait.csv").read_bytes()
    df = sentinelles.parse(raw, as_of=date(2026, 12, 2))
    files.save_dataset(df, 1, 2)
    recipe = {"steps": [{"key": "rename_columns", "params": {"mapping": "value:incidence"}}]}
    response = client.post(URL, json={**BODY, "version": 2, "recipe": recipe})
    assert response.status_code == 200
    result = response.json()
    assert result["after"]["rowCount"] == 8
    assert "value" in result["before"]["columns"]
    assert "incidence" in result["after"]["columns"]
    assert result["after"]["rows"] == result["before"]["rows"]


def test_balancing(client):
    """L'aperçu inclut le rééchantillonnage et les effectifs avant et après."""
    df = pd.DataFrame({"x": [1, 2, 3, 4], "y": ["A", "A", "A", "B"]})
    files.save_dataset(df, 1, 1)
    step = {"key": "balance", "params": {"target": "y", "method": "oversample"}}
    response = client.post(URL, json={**BODY, "recipe": {"steps": [step]}})
    assert response.status_code == 200
    assert response.json()["before"]["rowCount"] == 4
    assert response.json()["after"]["rowCount"] == 6


def test_json_values(client):
    """Les dates sont en ISO, les valeurs absentes et infinies deviennent null."""
    df = pd.DataFrame({"jour": [date(2026, 1, 1), None], "x": [float("inf"), None]})
    files.save_dataset(df, 1, 1)
    response = client.post(URL, json=BODY)
    assert response.status_code == 200
    assert response.json()["after"]["rows"] == [["2026-01-01", None], [None, None]]


@pytest.mark.parametrize(
    ("changes", "status"),
    [
        ({"datasetId": 2}, 404),
        ({"version": 2}, 404),
        ({"datasetId": 0}, 422),
        ({"version": -1}, 422),
        ({"rows": 0}, 422),
        ({"rows": 101}, 422),
        ({"rows": True}, 422),
        ({"recipe": {}}, 422),
        ({"recipe": {"steps": [{}]}}, 422),
        ({"recipe": {"steps": [{"key": "  "}]}}, 422),
        ({"recipe": {"steps": [{"key": "inconnue"}]}}, 404),
        ({"recipe": {"steps": [{"key": "impute", "params": None}]}}, 422),
        ({"recipe": {"steps": [{"key": "impute", "params": {"key": "x"}}]}}, 422),
        ({"recipe": {"steps": [{"key": "impute", "params": {"strategy": "abc"}}]}}, 422),
        ({"recipe": {"steps": [{"key": "scale", "params": {"columns": "inconnue"}}]}}, 422),
    ],
)
def test_invalid_preview(client, changes, status):
    """Distingue les ressources absentes des configurations incorrectes."""
    files.save_dataset(pd.DataFrame({"x": [1, 2]}), 1, 1)
    response = client.post(URL, json={**BODY, **changes})
    assert response.status_code == status
    assert response.json()["detail"]
