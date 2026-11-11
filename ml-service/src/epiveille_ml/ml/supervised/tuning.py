"""Recherche des meilleurs réglages. (Lot 2)"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from epiveille_ml.core.errors import NotImplementedYet

if TYPE_CHECKING:
    import pandas as pd


def tune(
    family: str,
    key: str,
    X: pd.DataFrame,
    y: pd.Series,
    search: str = "random",
    n_iter: int = 30,
) -> dict[str, Any]:
    """search : "grid" ou "random". Renvoie les meilleurs réglages et leur score."""
    raise NotImplementedYet("Réglage des hyperparamètres", "lot 2")
