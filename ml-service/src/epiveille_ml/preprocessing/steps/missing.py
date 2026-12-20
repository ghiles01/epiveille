"""Valeurs manquantes. (Lot 2)"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from epiveille_ml.core.errors import DataValidationError
from epiveille_ml.core.registry import Param, register
from epiveille_ml.preprocessing.steps.base import BaseStep

if TYPE_CHECKING:
    import pandas as pd
    from sklearn.impute import KNNImputer


class _ColumnStep(BaseStep):
    """Sélection commune aux deux traitements des valeurs manquantes."""

    def __init__(self, columns: str = "") -> None:
        names = [name.strip() for name in columns.split(",") if name.strip()]
        self.columns = list(dict.fromkeys(names))

    def _check_columns(self, df: pd.DataFrame, columns: list[str]) -> None:
        missing = [name for name in columns if name not in df.columns]
        if missing:
            raise DataValidationError(f"Colonnes introuvables : {', '.join(missing)}")


class _Impute(_ColumnStep):
    """Apprend les valeurs de remplacement sur les données d'entraînement."""

    def __init__(self, strategy: str = "median", columns: str = "") -> None:
        super().__init__(columns)
        self.strategy = strategy
        self.selected: list[str] | None = None
        self.values: dict[str, Any] = {}
        self.knn: KNNImputer | None = None

    def fit(self, df: pd.DataFrame) -> _Impute:
        self.selected = None
        self.values = {}
        self.knn = None
        self._check_columns(df, self.columns)
        columns = self.columns or list(df.columns)
        if self.strategy in ("mean", "median", "knn"):
            numeric = df.select_dtypes(include="number").columns
            columns = self.columns or list(numeric)
            for name in columns:
                if name not in numeric:
                    raise DataValidationError(f"La colonne {name} doit être numérique.")

        for name in columns:
            series = df[name]
            if self.strategy == "ffill":
                continue
            if series.isna().all():
                raise DataValidationError(f"Aucune valeur connue dans la colonne {name}.")
            if self.strategy == "mean":
                self.values[name] = series.mean()
            elif self.strategy == "median":
                self.values[name] = series.median()
            elif self.strategy == "most_frequent":
                self.values[name] = series.mode().iloc[0]

        if self.strategy == "knn" and columns:
            from sklearn.impute import KNNImputer

            self.knn = KNNImputer().fit(df[columns])
        self.selected = columns
        return self

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        if self.selected is None:
            raise RuntimeError("Appeler fit() avant transform().")
        columns = self.selected
        self._check_columns(df, columns)
        result = df.copy()
        if not columns or df.empty:
            return result
        if self.strategy == "ffill":
            # L'ordre est celui du tableau fourni, sans emprunter de valeur future.
            result[columns] = df[columns].ffill()
        elif self.knn is not None:
            result[columns] = self.knn.transform(df[columns])
        else:
            for name, value in self.values.items():
                series = df[name]
                if not series.isna().any():
                    continue
                if self.strategy in ("mean", "median"):
                    series = series.astype(float)
                result[name] = series.fillna(value)
        return result


class _DropMissingRows(_ColumnStep):
    """Retire les lignes incomplètes en conservant les index d'origine."""

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        self._check_columns(df, self.columns)
        return df.dropna(subset=self.columns or None)


@register(
    "preprocessing",
    "impute",
    "Remplir les valeurs manquantes",
    implemented=True,
    description="Remplace les trous par une valeur calculée.",
    params=(
        Param(
            "strategy",
            "choice",
            "median",
            "Méthode",
            choices=("mean", "median", "most_frequent", "knn", "ffill"),
        ),
        Param(
            "columns", "str", "", "Colonnes", help="Noms séparés par des virgules. Vide = toutes."
        ),
    ),
)
def impute(**params: Any) -> Any:
    return _Impute(**params)


@register(
    "preprocessing",
    "drop_missing_rows",
    "Supprimer les lignes incomplètes",
    implemented=True,
    description="Retire les lignes avec des valeurs manquantes.",
    params=(
        Param(
            "columns", "str", "", "Colonnes", help="Noms séparés par des virgules. Vide = toutes."
        ),
    ),
)
def drop_missing_rows(**params: Any) -> Any:
    return _DropMissingRows(**params)
