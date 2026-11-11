"""Motifs séquentiels (bonus). (Lot 4)"""

from __future__ import annotations

from typing import Any

from epiveille_ml.core.errors import NotImplementedYet
from epiveille_ml.core.registry import Param, register


@register(
    "rules",
    "sequences",
    "Motifs séquentiels",
    description="Enchaînements d'événements qui se répètent dans le temps.",
    params=(
        Param("min_support", "float", 0.05, "Support minimum", min=0.001, max=1.0),
        Param("max_length", "int", 4, "Longueur maximale", min=2, max=10),
    ),
)
def sequences(**params: Any) -> Any:
    raise NotImplementedYet("Motifs séquentiels", "lot 4")
