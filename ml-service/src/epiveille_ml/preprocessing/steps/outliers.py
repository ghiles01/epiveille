"""Valeurs aberrantes. (Lot 2)"""

from __future__ import annotations

from typing import Any

from epiveille_ml.core.errors import NotImplementedYet
from epiveille_ml.core.registry import Param, register


@register(
    "preprocessing",
    "outliers",
    "Traiter les valeurs aberrantes",
    description="Repère les valeurs extrêmes et les traite.",
    params=(
        Param("method", "choice", "iqr", "Détection", choices=("iqr", "zscore")),
        Param("factor", "float", 1.5, "Seuil", min=0.5, max=10.0),
        Param("action", "choice", "clip", "Action", choices=("remove", "clip", "flag")),
        Param(
            "columns", "str", "", "Colonnes", help="Noms séparés par des virgules. Vide = toutes."
        ),
    ),
)
def outliers(**params: Any) -> Any:
    raise NotImplementedYet("Traiter les valeurs aberrantes", "lot 2")
