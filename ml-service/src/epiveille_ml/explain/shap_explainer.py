"""SHAP : contribution de chaque variable à une prédiction. (Lot 2)"""

from __future__ import annotations

from typing import Any

from epiveille_ml.core.errors import NotImplementedYet
from epiveille_ml.core.registry import Param, register


@register(
    "explain",
    "shap",
    "SHAP",
    description="Contribution de chaque variable, avec interactions pour les arbres (TreeSHAP).",
    params=(Param("interactions", "bool", True, "Calculer les interactions"),),
)
def shap(**params: Any) -> Any:
    raise NotImplementedYet("SHAP", "lot 2")
