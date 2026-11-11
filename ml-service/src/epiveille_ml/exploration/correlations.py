"""Corrélations entre variables. (Lot 1)"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from epiveille_ml.core.errors import NotImplementedYet

if TYPE_CHECKING:
    import pandas as pd


def correlation_matrix(df: pd.DataFrame, method: str = "pearson") -> dict[str, Any]:
    """Matrice de corrélation des colonnes numériques (pearson ou spearman)."""
    raise NotImplementedYet("Matrice de corrélation", "lot 1")


def target_correlations(df: pd.DataFrame, target: str) -> dict[str, float]:
    """Lien de chaque variable avec la variable à prédire."""
    raise NotImplementedYet("Corrélations avec la cible", "lot 1")
