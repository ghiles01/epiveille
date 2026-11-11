"""Mise à l'échelle. (Lot 2)"""

from __future__ import annotations

from typing import Any

from epiveille_ml.core.errors import NotImplementedYet
from epiveille_ml.core.registry import Param, register


@register(
    "preprocessing",
    "scale",
    "Mettre à l'échelle",
    description="Rend les variables numériques comparables.",
    params=(
        Param("method", "choice", "standard", "Méthode", choices=("standard", "minmax", "robust")),
        Param(
            "columns", "str", "", "Colonnes", help="Noms séparés par des virgules. Vide = toutes."
        ),
    ),
)
def scale(**params: Any) -> Any:
    raise NotImplementedYet("Mettre à l'échelle", "lot 2")
