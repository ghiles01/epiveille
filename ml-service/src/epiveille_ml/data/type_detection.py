"""Détection du type de chaque colonne d'un jeu de données. (Lot 1)"""

from __future__ import annotations

from typing import TYPE_CHECKING

from epiveille_ml.core.errors import NotImplementedYet

if TYPE_CHECKING:
    import pandas as pd


COLUMN_TYPES = ("number", "category", "date", "text", "boolean")


def detect_types(df: pd.DataFrame) -> dict[str, str]:
    """Renvoie {nom de colonne: type}, avec un type parmi COLUMN_TYPES."""
    raise NotImplementedYet("Détection des types de colonnes", "lot 1")
