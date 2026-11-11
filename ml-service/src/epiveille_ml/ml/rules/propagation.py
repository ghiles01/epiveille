"""Ordre de propagation entre régions. (Lot 4)"""

from __future__ import annotations

from typing import TYPE_CHECKING

from epiveille_ml.core.errors import NotImplementedYet

if TYPE_CHECKING:
    import pandas as pd


def mine_propagation(epidemic_starts: pd.DataFrame, max_lag_weeks: int = 2) -> pd.DataFrame:
    """Règles « quand A entre en épidémie, B y entre dans les N semaines ».

    Colonnes : from_region, to_region, lag_weeks, support, confidence.
    """
    raise NotImplementedYet("Règles de propagation", "lot 4")
