"""Séparation entraînement / test. (Lot 2)"""

from __future__ import annotations

from typing import TYPE_CHECKING

from epiveille_ml.core.errors import NotImplementedYet

if TYPE_CHECKING:
    import pandas as pd


SPLIT_METHODS = ("random", "stratified", "temporal")


def split(
    df: pd.DataFrame,
    target: str,
    method: str = "random",
    test_size: float = 0.2,
    time_column: str | None = None,
    seed: int = 42,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Renvoie (entraînement, test). "temporal" : le test est la fin de la période."""
    raise NotImplementedYet("Séparation des données", "lot 2")
