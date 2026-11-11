"""Valeurs manquantes. (Lot 2)"""

from __future__ import annotations

from typing import Any

from epiveille_ml.core.errors import NotImplementedYet
from epiveille_ml.core.registry import Param, register


@register(
    "preprocessing",
    "impute",
    "Remplir les valeurs manquantes",
    description="Remplace les trous par une valeur calculée.",
    params=(
        Param(
            "strategy",
            "choice",
            "median",
            "Méthode",
            choices=("mean", "median", "most_frequent", "knn", "ffill"),
        ),
        Param(
            "columns", "str", "", "Colonnes", help="Noms séparés par des virgules. Vide = toutes."
        ),
    ),
)
def impute(**params: Any) -> Any:
    raise NotImplementedYet("Remplir les valeurs manquantes", "lot 2")


@register(
    "preprocessing",
    "drop_missing_rows",
    "Supprimer les lignes incomplètes",
    description="Retire les lignes avec des valeurs manquantes.",
    params=(
        Param(
            "columns", "str", "", "Colonnes", help="Noms séparés par des virgules. Vide = toutes."
        ),
    ),
)
def drop_missing_rows(**params: Any) -> Any:
    raise NotImplementedYet("Supprimer les lignes incomplètes", "lot 2")
