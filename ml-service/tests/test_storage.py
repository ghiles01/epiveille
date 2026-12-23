"""Stockage Parquet des imports et relecture par version ou par référence."""

from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from epiveille_ml.core.errors import DataValidationError, NotFoundError
from epiveille_ml.data.connectors import sentinelles
from epiveille_ml.data.loader import load_dataset, read_table
from epiveille_ml.storage import files

DATA = Path(__file__).parent / "data"


@pytest.fixture(autouse=True)
def temporary_storage(tmp_path, monkeypatch):
    """Isole chaque test du stockage de l'application."""
    monkeypatch.setattr(files, "storage_root", lambda: tmp_path)


def test_round_trip(tmp_path):
    """Conserve les types, les codes, les valeurs absentes et l'index."""
    df = pd.DataFrame(
        {"code": ["01", "02"], "age": [5, 6], "taux": [None, 2.5], "actif": [True, False]},
        index=[8, 2],
    )
    path = files.save_dataset(df, 12, 1)
    assert path == tmp_path / "datasets" / "12" / "v1.parquet"
    pd.testing.assert_frame_equal(files.load_dataset(12, 1), df)


def test_versions():
    """La référence désigne la plus grande version numérique du bon jeu."""
    first = read_table(str(DATA / "odisse_extrait.csv"))
    second = sentinelles.parse(
        (DATA / "sentinelles_extrait.csv").read_bytes(), as_of=date(2026, 12, 2)
    )
    files.save_dataset(first, 12, 2)
    files.save_dataset(second, 12, 10)
    files.save_dataset(first, 13, 11)
    pd.testing.assert_frame_equal(load_dataset("ds:12"), second)
    pd.testing.assert_frame_equal(files.load_dataset(12, 2), first)
    pd.testing.assert_frame_equal(load_dataset("ds:13"), first)


def test_existing_version():
    """Une seconde écriture laisse la version initiale intacte."""
    original = pd.DataFrame({"x": [1]})
    files.save_dataset(original, 1, 1)
    with pytest.raises(DataValidationError, match="existe déjà"):
        files.save_dataset(pd.DataFrame({"x": [2]}), 1, 1)
    pd.testing.assert_frame_equal(load_dataset("ds:1"), original)


def test_failed_write():
    """Une erreur de conversion ne publie aucune version incomplète."""
    with pytest.raises(DataValidationError):
        files.save_dataset(pd.DataFrame({"x": [1, "texte"]}), 1, 1)
    with pytest.raises(NotFoundError):
        load_dataset("ds:1")


def test_missing_version():
    """Une version absente ne doit pas être remplacée par une autre."""
    files.save_dataset(pd.DataFrame({"x": [1]}), 1, 1)
    with pytest.raises(NotFoundError):
        files.load_dataset(1, 2)


def test_invalid_parquet():
    """Un fichier illisible donne une erreur métier."""
    path = files.dataset_path(1, 1)
    path.parent.mkdir(parents=True)
    path.write_bytes(b"invalide")
    with pytest.raises(DataValidationError, match="Parquet"):
        files.load_dataset(1, 1)


@pytest.mark.parametrize("value", [0, -1, True, 1.5, "../"])
def test_invalid_identifiers(value):
    """Les identifiants et versions sont des entiers strictement positifs."""
    with pytest.raises(DataValidationError):
        files.save_dataset(pd.DataFrame(), value, 1)
    with pytest.raises(DataValidationError):
        files.load_dataset(1, value)


@pytest.mark.parametrize("ref", ["", "12", "ds:0", "ds:-1", "ds:../1", "ds:1/2"])
def test_invalid_reference(ref):
    """Une référence mal formée est rejetée avant la lecture."""
    with pytest.raises(DataValidationError):
        load_dataset(ref)


def test_demo():
    """Les jeux de démonstration restent disponibles sans stockage local."""
    assert "diagnostic" in load_dataset("demo:breast_cancer")
