"""Réduction de dimension. (Lot 2)"""

from __future__ import annotations

from typing import Any

from epiveille_ml.core.errors import NotImplementedYet
from epiveille_ml.core.registry import Param, register


@register(
    "preprocessing",
    "pca",
    "Analyse en composantes principales",
    description="Résume les variables en quelques axes.",
    params=(Param("n_components", "int", 2, "Nombre d'axes", min=1, max=50),),
)
def pca(**params: Any) -> Any:
    raise NotImplementedYet("Analyse en composantes principales", "lot 2")
