"""Profils de saisons : une ligne par région et saison. (Lot 1)"""

from __future__ import annotations

from typing import TYPE_CHECKING

from epiveille_ml.core.errors import NotImplementedYet

if TYPE_CHECKING:
    import pandas as pd


def build_season_profiles(observations: pd.DataFrame) -> pd.DataFrame:
    """Début, pic, intensité, durée, vitesses de montée et de descente, parts par âge."""
    raise NotImplementedYet("Profils de saisons", "lot 1")
