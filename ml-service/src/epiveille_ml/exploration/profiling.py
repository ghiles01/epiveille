"""Profil d'un jeu de données. (Lot 1)"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from epiveille_ml.core.errors import NotImplementedYet

if TYPE_CHECKING:
    import pandas as pd


def profile_dataset(df: pd.DataFrame) -> dict[str, Any]:
    """Lignes, colonnes, types, valeurs manquantes et doublons, colonne par colonne."""
    raise NotImplementedYet("Profil d'un jeu de données", "lot 1")
