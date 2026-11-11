"""Suivi de la qualité des prévisions. (Lot 3)"""

from __future__ import annotations

from typing import TYPE_CHECKING

from epiveille_ml.core.errors import NotImplementedYet

if TYPE_CHECKING:
    pass


def forecast_error(window_weeks: int = 3) -> dict[str, float]:
    """Erreur des dernières semaines, maintenant que les vraies valeurs sont connues."""
    raise NotImplementedYet("Erreur récente des prévisions", "lot 3")
