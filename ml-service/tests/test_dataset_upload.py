"""Import multipart et relecture des fichiers de l'atelier."""

from datetime import date
from io import BytesIO
from pathlib import Path

import pandas as pd
import pytest

from epiveille_ml.api.routers import datasets
from epiveille_ml.core.errors import DataValidationError
from epiveille_ml.data.connectors import sentinelles
from epiveille_ml.data.loader import load_dataset, read_table
from epiveille_ml.storage import files

DATA = Path(__file__).parent / "data"


@pytest.fixture(autouse=True)
def temporary_storage(tmp_path, monkeypatch):
    """Isole les imports du volume de l'application."""
    monkeypatch.setattr(files, "storage_root", lambda: tmp_path)


def test_upload_odisse_csv(client):
    """L'import conserve les codes de région et les valeurs manquantes d'Odissé."""
    path = DATA / "odisse_extrait.csv"
    response = client.post("/datasets", files={"file": (path.name, path.read_bytes())})
    assert response.status_code == 201
    result = response.json()
    assert 0 < result["id"] < 2**53
    assert result == {
        "id": result["id"],
        "name": path.name,
        "origin": "UPLOADED",
        "latestVersion": 1,
        "description": "Jeu de données importé.",
    }
    df = load_dataset(f"ds:{result['id']}")
    pd.testing.assert_frame_equal(df, read_table(str(path)))
    assert df["region"].iloc[0] == "01"
    assert df.isna().sum().sum() == 7


def test_upload_sentinelles_xlsx(client):
    """Un classeur des observations Sentinelles est relu depuis le Parquet."""
    path = DATA / "sentinelles_extrait.csv"
    df = sentinelles.parse(path.read_bytes(), as_of=date(2026, 12, 2))
    workbook = BytesIO()
    df.to_excel(workbook, index=False, engine="openpyxl")
    response = client.post("/datasets", files={"file": ("données.XLSX", workbook.getvalue())})
    assert response.status_code == 201
    saved = files.load_dataset(response.json()["id"], 1)
    assert saved["week"].tolist() == df["week"].tolist()
    assert saved["value"].tolist() == df["value"].tolist()


def test_upload_collision(client, monkeypatch):
    """Deux imports de même nom conservent leurs données malgré un identifiant déjà pris."""
    numbers = iter([11, 11, 12])
    monkeypatch.setattr(datasets, "randbelow", lambda limit: next(numbers))
    for expected_id, age in [(12, 25), (13, 30)]:
        upload = ("../patients.csv", f"age\n{age}\n".encode())
        response = client.post("/datasets", files={"file": upload})
        assert response.status_code == 201
        assert response.json()["name"] == "patients.csv"
        assert response.json()["id"] == expected_id
    assert files.load_dataset(12, 1)["age"].tolist() == [25]
    assert files.load_dataset(13, 1)["age"].tolist() == [30]


@pytest.mark.parametrize(
    ("name", "content"),
    [
        ("autre.txt", b"a,b\n1,2"),
        ("vide.csv", b""),
        ("entete.csv", b"a,b\n"),
        ("manquants.csv", b"a,b\n,\n"),
        ("doublons.csv", b"a,a\n1,2"),
        ("invalide.csv", b"a,b\n1,2,3"),
        ("invalide.xlsx", b"abc"),
    ],
)
def test_invalid_upload(client, tmp_path, name, content):
    """Un fichier refusé ne laisse aucune version dans le stockage."""
    response = client.post("/datasets", files={"file": (name, content)})
    assert response.status_code == 422
    assert response.json()["detail"]
    assert not list(tmp_path.iterdir())


def test_missing_upload(client):
    """Le champ multipart file est requis."""
    assert client.post("/datasets").status_code == 422


def test_failed_save(client, monkeypatch):
    """Une erreur de sauvegarde libère le dossier réservé."""

    def fail(df, dataset_id, version):
        raise DataValidationError("Conversion impossible.")

    monkeypatch.setattr(datasets, "randbelow", lambda limit: 11)
    monkeypatch.setattr(files, "save_dataset", fail)
    response = client.post("/datasets", files={"file": ("age.csv", b"age\n25")})
    assert response.status_code == 422
    assert not files.dataset_path(12, 1).parent.exists()
