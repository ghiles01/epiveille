"""Qualité d'un clustering. (Lot 4)"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from epiveille_ml.core.errors import NotImplementedYet

if TYPE_CHECKING:
    import pandas as pd


def quality(X: pd.DataFrame, labels: Any) -> dict[str, float]:
    """Silhouette, Davies-Bouldin et Calinski-Harabasz."""
    raise NotImplementedYet("Qualité d'un clustering", "lot 4")


def elbow(X: pd.DataFrame, k_values: range = range(2, 11)) -> dict[int, float]:
    """Inertie de K-means pour chaque k : la courbe du coude."""
    raise NotImplementedYet("Courbe du coude", "lot 4")


def k_distance(X: pd.DataFrame, k: int = 5) -> list[float]:
    """Distances au k-ième voisin, triées : aide à choisir eps pour DBSCAN."""
    raise NotImplementedYet("Courbe des k-distances", "lot 4")
