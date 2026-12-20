"""Encodage des catégories. (Lot 2)"""

from __future__ import annotations

from typing import Any

import pandas as pd

from epiveille_ml.core.errors import DataValidationError, InvalidParamsError
from epiveille_ml.core.registry import Param, register
from epiveille_ml.data.type_detection import detect_types
from epiveille_ml.preprocessing.steps.base import BaseStep


class _Encoder(BaseStep):
    """Apprend les catégories observées et leur ordre sur l'entraînement seul."""

    def __init__(self, columns: str = "") -> None:
        names = [name.strip() for name in columns.split(",") if name.strip()]
        if columns.strip() and not names:
            raise InvalidParamsError("Indiquez les noms des colonnes à encoder.")
        self.columns = list(dict.fromkeys(names))
        self.categories: dict[str, pd.Index] | None = None

    def fit(self, df: pd.DataFrame) -> _Encoder:
        self.categories = None
        columns = self.columns
        if not columns:
            types = detect_types(df)
            columns = [name for name, kind in types.items() if kind in ("category", "boolean")]

        categories = {}
        for name in columns:
            if name not in df.columns:
                raise DataValidationError(f"Colonne introuvable : {name}")
            series = df[name].dropna()
            if series.empty:
                raise DataValidationError(f"Aucune catégorie connue dans la colonne {name}.")
            if isinstance(series.dtype, pd.CategoricalDtype) and series.cat.ordered:
                categories[name] = series.cat.remove_unused_categories().cat.categories
            else:
                categories[name] = pd.Categorical(series.to_numpy()).categories
        self.categories = categories
        return self

    def _check_columns(self, df: pd.DataFrame) -> dict[str, pd.Index]:
        if self.categories is None:
            raise RuntimeError("Appeler fit() avant transform().")
        for name in self.categories:
            if name not in df.columns:
                raise DataValidationError(f"Colonne introuvable : {name}")
        return self.categories


class _OneHot(_Encoder):
    """Une catégorie inconnue ou manquante produit des zéros sur toutes les indicatrices."""

    def __init__(self, columns: str = "", drop_first: bool = False) -> None:
        super().__init__(columns)
        self.drop_first = drop_first

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        categories = self._check_columns(df)
        parts = [df.drop(columns=list(categories))]
        for name, levels in categories.items():
            codes = levels.get_indexer(df[name])
            values = pd.Series(pd.Categorical.from_codes(codes, categories=levels), index=df.index)
            parts.append(
                pd.get_dummies(values, prefix=name, drop_first=self.drop_first, dtype="int8")
            )
        result = pd.concat(parts, axis=1)
        if not result.columns.is_unique:
            raise DataValidationError("L'encodage one-hot produit des noms de colonnes en double.")
        return result


class _Ordinal(_Encoder):
    """Numérote les catégories à partir de zéro et réserve -1 aux valeurs inconnues."""

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        categories = self._check_columns(df)
        result = df.copy()
        for name, levels in categories.items():
            # get_indexer renvoie -1 pour les catégories inconnues et les valeurs manquantes.
            codes = levels.get_indexer(df[name])
            result[name] = pd.Series(codes, index=df.index).mask(df[name].isna())
        return result


@register(
    "preprocessing",
    "one_hot",
    "Encodage one-hot",
    description="Une colonne par catégorie.",
    implemented=True,
    params=(
        Param(
            "columns", "str", "", "Colonnes", help="Noms séparés par des virgules. Vide = toutes."
        ),
        Param("drop_first", "bool", False, "Retirer la première catégorie"),
    ),
)
def one_hot(**params: Any) -> Any:
    return _OneHot(**params)


@register(
    "preprocessing",
    "ordinal",
    "Encodage ordinal",
    description="Un numéro par catégorie, quand elles ont un ordre.",
    implemented=True,
    params=(
        Param(
            "columns", "str", "", "Colonnes", help="Noms séparés par des virgules. Vide = toutes."
        ),
    ),
)
def ordinal(**params: Any) -> Any:
    return _Ordinal(**params)
