"""Modèle statistique de comparaison. (Lot 3)"""

from __future__ import annotations

from typing import Any

from epiveille_ml.core.errors import NotImplementedYet
from epiveille_ml.core.registry import Param, register


@register(
    "forecasting",
    "sarima",
    "SARIMA",
    description="Modèle classique de séries temporelles.",
    params=(
        Param("order", "str", "1,0,1", "Ordre (p,d,q)"),
        Param("seasonal_order", "str", "1,1,1,52", "Ordre saisonnier"),
    ),
)
def sarima(**params: Any) -> Any:
    raise NotImplementedYet("SARIMA", "lot 3")
