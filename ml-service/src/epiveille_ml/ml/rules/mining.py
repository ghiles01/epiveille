"""Extraction de règles d'association (mlxtend). (Lot 4)"""

from __future__ import annotations

from typing import Any

from epiveille_ml.core.errors import NotImplementedYet
from epiveille_ml.core.registry import Param, register


@register(
    "rules",
    "apriori",
    "Apriori",
    description="Algorithme classique d'extraction de règles.",
    params=(
        Param("min_support", "float", 0.05, "Support minimum", min=0.001, max=1.0),
        Param("min_confidence", "float", 0.6, "Confiance minimum", min=0.0, max=1.0),
        Param("min_lift", "float", 1.2, "Lift minimum", min=0.0),
    ),
)
def apriori(**params: Any) -> Any:
    raise NotImplementedYet("Apriori", "lot 4")


@register(
    "rules",
    "fpgrowth",
    "FP-Growth",
    description="Plus rapide qu'Apriori sur de gros volumes.",
    params=(
        Param("min_support", "float", 0.05, "Support minimum", min=0.001, max=1.0),
        Param("min_confidence", "float", 0.6, "Confiance minimum", min=0.0, max=1.0),
        Param("min_lift", "float", 1.2, "Lift minimum", min=0.0),
    ),
)
def fpgrowth(**params: Any) -> Any:
    raise NotImplementedYet("FP-Growth", "lot 4")
