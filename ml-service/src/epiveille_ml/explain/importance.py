"""Importance des variables. (Lot 2)"""

from __future__ import annotations

from typing import Any

from epiveille_ml.core.errors import NotImplementedYet
from epiveille_ml.core.registry import Param, register


@register(
    "explain",
    "importance",
    "Importance des variables",
    description="Quelles variables comptent le plus pour le modèle.",
    params=(
        Param("method", "choice", "permutation", "Méthode", choices=("builtin", "permutation")),
    ),
)
def importance(**params: Any) -> Any:
    raise NotImplementedYet("Importance des variables", "lot 2")
