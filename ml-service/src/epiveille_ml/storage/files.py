"""Fichiers produits par la plateforme : jeux de données, modèles, images, rapports.

Tout passe par ces fonctions, jamais par des chemins écrits en dur. (Lot 1)
"""

from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd
from pyarrow import ArrowInvalid, ArrowTypeError

from epiveille_ml.core.config import get_settings
from epiveille_ml.core.errors import DataValidationError, NotFoundError


def storage_root() -> Path:
    """Le dossier racine des fichiers."""
    return Path(get_settings().storage_dir)


def dataset_path(dataset_id: int, version: int) -> Path:
    """Où est rangée une version d'un jeu de données."""
    for value in (dataset_id, version):
        if isinstance(value, bool) or not isinstance(value, int) or value < 1:
            raise DataValidationError("Identifiant et version doivent être des entiers positifs.")
    return storage_root() / "datasets" / str(dataset_id) / f"v{version}.parquet"


def save_dataset(df: pd.DataFrame, dataset_id: int, version: int) -> Path:
    """Enregistre une version d'un jeu de données au format parquet."""
    path = dataset_path(dataset_id, version)
    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=path.parent) as directory:
        temporary = Path(directory) / path.name
        try:
            df.to_parquet(temporary, engine="pyarrow")
        except (ArrowInvalid, ArrowTypeError, ValueError) as error:
            raise DataValidationError("Données incompatibles avec le format Parquet.") from error
        # Publier le fichier complet sans écraser une version créée en parallèle.
        try:
            path.hardlink_to(temporary)
        except FileExistsError as error:
            raise DataValidationError("Cette version existe déjà.") from error
    return path


def load_dataset(dataset_id: int, version: int) -> pd.DataFrame:
    """Relit une version d'un jeu de données."""
    path = dataset_path(dataset_id, version)
    try:
        return pd.read_parquet(path, engine="pyarrow")
    except FileNotFoundError as error:
        message = f"Jeu de données {dataset_id} version {version} introuvable."
        raise NotFoundError(message) from error
    except ArrowInvalid as error:
        raise DataValidationError("Fichier Parquet invalide.") from error
