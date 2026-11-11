"""Contrefactuels (DiCE). (Lot 2)"""

from __future__ import annotations

from typing import Any

from epiveille_ml.core.errors import NotImplementedYet
from epiveille_ml.core.registry import Param, register


@register(
    "explain",
    "dice",
    "Contrefactuels",
    description="Les plus petits changements qui donneraient un autre résultat.",
    params=(
        Param("n_counterfactuals", "int", 3, "Nombre de scénarios", min=1, max=10),
        Param("immutable", "str", "", "Variables qui ne peuvent pas changer"),
        Param(
            "preference", "choice", "proximity", "Préférence", choices=("proximity", "diversity")
        ),
    ),
)
def dice(**params: Any) -> Any:
    raise NotImplementedYet("Contrefactuels", "lot 2")
