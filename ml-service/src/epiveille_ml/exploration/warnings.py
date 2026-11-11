"""Avertissements automatiques sur un jeu de données. (Lot 1)"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from epiveille_ml.core.errors import NotImplementedYet

if TYPE_CHECKING:
    import pandas as pd


def detect_warnings(df: pd.DataFrame, target: str | None = None) -> list[dict[str, Any]]:
    """Colonnes constantes ou dupliquées, beaucoup de manquants, classes déséquilibrées."""
    raise NotImplementedYet("Avertissements automatiques", "lot 1")
