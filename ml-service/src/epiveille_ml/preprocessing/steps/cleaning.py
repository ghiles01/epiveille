"""Nettoyage. (Lot 2)"""

from __future__ import annotations

from typing import Any

from epiveille_ml.core.errors import NotImplementedYet
from epiveille_ml.core.registry import Param, register


@register(
    "preprocessing",
    "drop_duplicates",
    "Supprimer les doublons",
    description="Retire les lignes identiques.",
)
def drop_duplicates(**params: Any) -> Any:
    raise NotImplementedYet("Supprimer les doublons", "lot 2")


@register(
    "preprocessing",
    "drop_columns",
    "Retirer des colonnes",
    description="Supprime les colonnes indiquées.",
    params=(
        Param(
            "columns", "str", "", "Colonnes", help="Noms séparés par des virgules. Vide = toutes."
        ),
    ),
)
def drop_columns(**params: Any) -> Any:
    raise NotImplementedYet("Retirer des colonnes", "lot 2")


@register(
    "preprocessing",
    "rename_columns",
    "Renommer des colonnes",
    description="Change le nom de colonnes.",
    params=(
        Param(
            "mapping", "str", "", "Correspondances", help="ancien:nouveau, séparés par des virgules"
        ),
    ),
)
def rename_columns(**params: Any) -> Any:
    raise NotImplementedYet("Renommer des colonnes", "lot 2")
