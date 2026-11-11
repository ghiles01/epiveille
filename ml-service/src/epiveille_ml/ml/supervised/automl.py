"""Mode automatique : essaie plusieurs algorithmes et les classe. (Lot 2)"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from epiveille_ml.core.errors import NotImplementedYet

if TYPE_CHECKING:
    import pandas as pd


def run_automl(
    df: pd.DataFrame,
    target: str,
    task: str,
    metric: str,
    algorithms: list[str] | None = None,
) -> list[dict[str, Any]]:
    """Renvoie le classement complet : [{"key": ..., "score": ..., "params": ...}, ...].

    task : "classification" ou "regression". algorithms=None : tous ceux implémentés.
    """
    raise NotImplementedYet("Mode automatique", "lot 2")
