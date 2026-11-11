"""Phase de l'épidémie : calme, début, pic, fin. (Lot 3)"""

from __future__ import annotations

from typing import TYPE_CHECKING

from epiveille_ml.core.errors import NotImplementedYet

if TYPE_CHECKING:
    import pandas as pd


PHASES = ("calm", "rising", "peak", "falling")


def epidemic_threshold(history: pd.DataFrame) -> pd.Series:
    """Seuil épidémique par semaine, calculé sur les saisons passées."""
    raise NotImplementedYet("Seuil épidémique", "lot 3")


def classify_phase(observations: pd.DataFrame, threshold: pd.Series) -> pd.Series:
    """Une phase par région et semaine. Début = deux semaines de suite au-dessus du seuil."""
    raise NotImplementedYet("Classification des phases", "lot 3")
