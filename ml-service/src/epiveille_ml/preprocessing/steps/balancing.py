"""Équilibrage des classes. (Lot 2)"""

from __future__ import annotations

from typing import Any

from epiveille_ml.core.errors import NotImplementedYet
from epiveille_ml.core.registry import Param, register


@register(
    "preprocessing",
    "balance",
    "Équilibrer les classes",
    description="Corrige un jeu de données où une classe est rare.",
    params=(
        Param(
            "method", "choice", "smote", "Méthode", choices=("oversample", "undersample", "smote")
        ),
        Param("target", "str", "", "Variable à prédire"),
    ),
)
def balance(**params: Any) -> Any:
    raise NotImplementedYet("Équilibrer les classes", "lot 2")
