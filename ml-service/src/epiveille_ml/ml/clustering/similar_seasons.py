"""Saisons passées les plus proches de la saison en cours. (Lot 4)"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from epiveille_ml.core.errors import NotImplementedYet

if TYPE_CHECKING:
    import pandas as pd


def find_similar_seasons(
    current_curve: pd.Series, past_curves: pd.DataFrame, top_k: int = 3
) -> list[dict[str, Any]]:
    """Compare le début de la saison en cours aux débuts des saisons passées (DTW).

    Renvoie [{"season": "2019-2020", "distance": 0.12}, ...], du plus proche au moins proche.
    """
    raise NotImplementedYet("Saisons semblables", "lot 4")
