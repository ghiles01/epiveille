"""Algorithmes de clustering. (Lot 4)"""

from __future__ import annotations

from typing import Any

from epiveille_ml.core.errors import NotImplementedYet
from epiveille_ml.core.registry import Param, register


@register(
    "clustering",
    "kmeans",
    "K-means",
    description="Simple et rapide.",
    params=(
        Param("n_clusters", "int", 4, "Nombre de groupes", min=2, max=20),
        Param("random_state", "int", 42, "Graine aléatoire"),
    ),
)
def kmeans(**params: Any) -> Any:
    raise NotImplementedYet("K-means", "lot 4")


@register(
    "clustering",
    "hierarchical",
    "Classification hiérarchique",
    description="Adaptée aux petits effectifs, avec dendrogramme.",
    params=(
        Param("n_clusters", "int", 4, "Nombre de groupes", min=2, max=20),
        Param("linkage", "choice", "ward", "Méthode", choices=("ward", "complete", "average")),
    ),
)
def hierarchical(**params: Any) -> Any:
    raise NotImplementedYet("Classification hiérarchique", "lot 4")


@register(
    "clustering",
    "dbscan",
    "DBSCAN",
    description="Sans nombre de groupes fixé, isole les points de bruit.",
    params=(
        Param("eps", "float", 0.5, "Rayon de voisinage", min=0.001),
        Param("min_samples", "int", 5, "Voisins minimum", min=1),
    ),
)
def dbscan(**params: Any) -> Any:
    raise NotImplementedYet("DBSCAN", "lot 4")


@register(
    "clustering",
    "gaussian_mixture",
    "Mélange de gaussiennes",
    description="Probabilité d'appartenance à chaque groupe.",
    params=(
        Param("n_components", "int", 4, "Nombre de groupes", min=2, max=20),
        Param("random_state", "int", 42, "Graine aléatoire"),
    ),
)
def gaussian_mixture(**params: Any) -> Any:
    raise NotImplementedYet("Mélange de gaussiennes", "lot 4")
