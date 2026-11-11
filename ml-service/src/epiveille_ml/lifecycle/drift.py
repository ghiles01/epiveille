"""Détection de dérive des données et de la cible (Evidently). (Lot 3)"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from epiveille_ml.core.errors import NotImplementedYet

if TYPE_CHECKING:
    import pandas as pd


def data_drift(reference: pd.DataFrame, current: pd.DataFrame) -> dict[str, Any]:
    """Part des variables qui ont dérivé, et détail par variable."""
    raise NotImplementedYet("Dérive des données", "lot 3")
