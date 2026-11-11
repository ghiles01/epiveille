"""Statistiques descriptives. (Lot 1)"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from epiveille_ml.core.errors import NotImplementedYet

if TYPE_CHECKING:
    import pandas as pd


def describe_columns(df: pd.DataFrame) -> dict[str, Any]:
    """Moyenne, médiane, quartiles pour les nombres ; valeurs fréquentes pour les catégories."""
    raise NotImplementedYet("Statistiques descriptives", "lot 1")
