"""Découpage en classes, nécessaire aux règles d'association. (Lot 2)"""

from __future__ import annotations

from typing import Any

from epiveille_ml.core.errors import NotImplementedYet
from epiveille_ml.core.registry import Param, register


@register(
    "preprocessing",
    "discretize",
    "Découper en classes",
    description="Transforme un nombre en classes (bas, moyen, élevé).",
    params=(
        Param(
            "method",
            "choice",
            "equal_frequency",
            "Méthode",
            choices=("equal_width", "equal_frequency", "custom"),
        ),
        Param("bins", "int", 3, "Nombre de classes", min=2, max=20),
        Param("labels", "str", "bas,moyen,élevé", "Noms des classes"),
        Param(
            "columns", "str", "", "Colonnes", help="Noms séparés par des virgules. Vide = toutes."
        ),
    ),
)
def discretize(**params: Any) -> Any:
    raise NotImplementedYet("Découper en classes", "lot 2")
