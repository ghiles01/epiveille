"""Clustering de courbes avec la distance DTW (tslearn). (Lot 4)"""

from __future__ import annotations

from typing import Any

from epiveille_ml.core.errors import NotImplementedYet
from epiveille_ml.core.registry import Param, register


@register(
    "clustering",
    "kmeans_dtw",
    "K-means DTW",
    description="Compare des courbes même décalées dans le temps.",
    params=(
        Param("n_clusters", "int", 4, "Nombre de groupes", min=2, max=20),
        Param("random_state", "int", 42, "Graine aléatoire"),
    ),
)
def kmeans_dtw(**params: Any) -> Any:
    raise NotImplementedYet("K-means DTW", "lot 4")
