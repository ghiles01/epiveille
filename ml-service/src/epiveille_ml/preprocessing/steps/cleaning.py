"""Nettoyage. (Lot 2)"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from epiveille_ml.core.errors import DataValidationError, InvalidParamsError
from epiveille_ml.core.registry import Param, register
from epiveille_ml.preprocessing.steps.base import BaseStep

if TYPE_CHECKING:
    import pandas as pd


class _DropDuplicates(BaseStep):
    """Conserve la première occurrence de chaque ligne et son index."""

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        return df.drop_duplicates()


class _DropColumns(BaseStep):
    """Retire les colonnes sélectionnées, ou toutes si le champ est vide."""

    def __init__(self, columns: str = "") -> None:
        names = [name.strip() for name in columns.split(",") if name.strip()]
        if columns.strip() and not names:
            raise InvalidParamsError("Indiquez les noms des colonnes à retirer.")
        self.columns = list(dict.fromkeys(names))

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        missing = [name for name in self.columns if name not in df.columns]
        if missing:
            raise DataValidationError(f"Colonnes introuvables : {', '.join(missing)}")
        return df.drop(columns=self.columns or df.columns)


class _RenameColumns(BaseStep):
    """Applique les correspondances simultanément et conserve des noms uniques."""

    def __init__(self, mapping: str = "") -> None:
        self.mapping: dict[str, str] = {}
        for pair in mapping.split(","):
            names = [name.strip() for name in pair.split(":")]
            if len(names) != 2 or not all(names):
                raise InvalidParamsError("Format attendu : ancien:nouveau, autre:nom.")
            old, new = names
            if old in self.mapping:
                raise InvalidParamsError(f"Colonne à renommer indiquée plusieurs fois : {old}.")
            self.mapping[old] = new

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        missing = [name for name in self.mapping if name not in df.columns]
        if missing:
            raise DataValidationError(f"Colonnes introuvables : {', '.join(missing)}")
        result = df.rename(columns=self.mapping)
        if not result.columns.is_unique:
            raise DataValidationError("Le renommage produit des noms de colonnes en double.")
        return result


@register(
    "preprocessing",
    "drop_duplicates",
    "Supprimer les doublons",
    description="Retire les lignes identiques.",
    implemented=True,
)
def drop_duplicates(**params: Any) -> Any:
    return _DropDuplicates(**params)


@register(
    "preprocessing",
    "drop_columns",
    "Retirer des colonnes",
    description="Supprime les colonnes indiquées.",
    implemented=True,
    params=(
        Param(
            "columns", "str", "", "Colonnes", help="Noms séparés par des virgules. Vide = toutes."
        ),
    ),
)
def drop_columns(**params: Any) -> Any:
    return _DropColumns(**params)


@register(
    "preprocessing",
    "rename_columns",
    "Renommer des colonnes",
    description="Change le nom de colonnes.",
    implemented=True,
    params=(
        Param(
            "mapping", "str", "", "Correspondances", help="ancien:nouveau, séparés par des virgules"
        ),
    ),
)
def rename_columns(**params: Any) -> Any:
    return _RenameColumns(**params)
