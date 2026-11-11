"""Encodage des catégories. (Lot 2)"""

from __future__ import annotations

from typing import Any

from epiveille_ml.core.errors import NotImplementedYet
from epiveille_ml.core.registry import Param, register


@register(
    "preprocessing",
    "one_hot",
    "Encodage one-hot",
    description="Une colonne par catégorie.",
    params=(
        Param(
            "columns", "str", "", "Colonnes", help="Noms séparés par des virgules. Vide = toutes."
        ),
        Param("drop_first", "bool", False, "Retirer la première catégorie"),
    ),
)
def one_hot(**params: Any) -> Any:
    raise NotImplementedYet("Encodage one-hot", "lot 2")


@register(
    "preprocessing",
    "ordinal",
    "Encodage ordinal",
    description="Un numéro par catégorie, quand elles ont un ordre.",
    params=(
        Param(
            "columns", "str", "", "Colonnes", help="Noms séparés par des virgules. Vide = toutes."
        ),
    ),
)
def ordinal(**params: Any) -> Any:
    raise NotImplementedYet("Encodage ordinal", "lot 2")
