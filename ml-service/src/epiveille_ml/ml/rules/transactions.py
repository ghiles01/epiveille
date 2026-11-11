"""Mise en forme des événements pour l'extraction de règles. (Lot 4)"""

from __future__ import annotations

from typing import TYPE_CHECKING

from epiveille_ml.core.errors import NotImplementedYet

if TYPE_CHECKING:
    import pandas as pd


def to_transactions(events: pd.DataFrame) -> pd.DataFrame:
    """Table booléenne : une ligne par région et semaine, une colonne par événement."""
    raise NotImplementedYet("Mise en transactions", "lot 4")
