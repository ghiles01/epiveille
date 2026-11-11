"""Fichiers produits par la plateforme : jeux de données, modèles, images, rapports.

Tout passe par ces fonctions, jamais par des chemins écrits en dur. (Lot 1)
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from epiveille_ml.core.config import get_settings
from epiveille_ml.core.errors import NotImplementedYet

if TYPE_CHECKING:
    import pandas as pd


def storage_root() -> Path:
    """Le dossier racine des fichiers."""
    return Path(get_settings().storage_dir)


def dataset_path(dataset_id: int, version: int) -> Path:
    """Où est rangée une version d'un jeu de données."""
    return storage_root() / "datasets" / str(dataset_id) / f"v{version}.parquet"


def save_dataset(df: pd.DataFrame, dataset_id: int, version: int) -> Path:
    """Enregistre une version d'un jeu de données au format parquet."""
    raise NotImplementedYet("Enregistrement d'un jeu de données", "lot 1")


def load_dataset(dataset_id: int, version: int) -> pd.DataFrame:
    """Relit une version d'un jeu de données."""
    raise NotImplementedYet("Lecture d'un jeu de données", "lot 1")
