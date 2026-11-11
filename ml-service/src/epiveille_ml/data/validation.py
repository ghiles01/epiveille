"""Contrôle des données reçues : format, types, valeurs plausibles. (Lot 1)

Prévu avec Pandera (à ajouter à requirements.txt)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from epiveille_ml.core.errors import NotImplementedYet

if TYPE_CHECKING:
    import pandas as pd


def validate(df: pd.DataFrame, source: str) -> pd.DataFrame:
    """Renvoie df si les données sont correctes, lève DataValidationError sinon.

    source : "sentinelles", "odisse" ou "upload".
    """
    raise NotImplementedYet("Contrôle des données", "lot 1")
