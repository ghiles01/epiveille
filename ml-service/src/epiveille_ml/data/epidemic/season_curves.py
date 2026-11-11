"""Courbes de saisons : la courbe hebdomadaire complète, normalisée. (Lot 1)"""

from __future__ import annotations

from typing import TYPE_CHECKING

from epiveille_ml.core.errors import NotImplementedYet

if TYPE_CHECKING:
    import pandas as pd


def build_season_curves(
    observations: pd.DataFrame, start_week: int = 40, end_week: int = 15
) -> pd.DataFrame:
    """Une ligne par région et saison, une colonne par semaine de la saison."""
    raise NotImplementedYet("Courbes de saisons", "lot 1")
