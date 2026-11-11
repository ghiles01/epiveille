"""Méthodes de référence : le modèle doit faire mieux qu'elles. (Lot 3)"""

from __future__ import annotations

from typing import Any

from epiveille_ml.core.errors import NotImplementedYet
from epiveille_ml.core.registry import Param, register


@register(
    "forecasting",
    "persistence",
    "Persistance",
    description="La semaine prochaine sera comme cette semaine.",
)
def persistence(**params: Any) -> Any:
    raise NotImplementedYet("Persistance", "lot 3")


@register(
    "forecasting",
    "seasonal_mean",
    "Référence saisonnière",
    description="Moyenne des mêmes semaines des saisons passées.",
    params=(Param("seasons", "int", 5, "Nombre de saisons", min=1, max=30),),
)
def seasonal_mean(**params: Any) -> Any:
    raise NotImplementedYet("Référence saisonnière", "lot 3")
