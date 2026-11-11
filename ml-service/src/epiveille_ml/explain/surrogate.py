"""Arbre de substitution : résume un modèle ou des groupes en règles lisibles. (Lot 2)"""

from __future__ import annotations

from typing import Any

from epiveille_ml.core.errors import NotImplementedYet
from epiveille_ml.core.registry import Param, register


@register(
    "explain",
    "surrogate_tree",
    "Arbre de substitution",
    description="Un petit arbre qui imite le modèle ou le clustering.",
    params=(Param("max_depth", "int", 3, "Profondeur maximale", min=1, max=8),),
)
def surrogate_tree(**params: Any) -> Any:
    raise NotImplementedYet("Arbre de substitution", "lot 2")
