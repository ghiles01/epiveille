"""ALE : effet d'une variable, fiable même si les variables sont liées. (Lot 2)"""

from __future__ import annotations

from typing import Any

from epiveille_ml.core.errors import NotImplementedYet
from epiveille_ml.core.registry import Param, register


@register(
    "explain",
    "ale",
    "ALE",
    description="Comment la prédiction change quand une variable augmente.",
    params=(
        Param("feature", "str", "", "Variable"),
        Param("bins", "int", 20, "Nombre d'intervalles", min=5, max=100),
    ),
)
def ale(**params: Any) -> Any:
    raise NotImplementedYet("ALE", "lot 2")
