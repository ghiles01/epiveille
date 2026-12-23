"""Mise à l'échelle. (Lot 2)"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import numpy as np

from epiveille_ml.core.errors import DataValidationError, InvalidParamsError
from epiveille_ml.core.registry import Param, register
from epiveille_ml.preprocessing.steps.base import BaseStep

if TYPE_CHECKING:
    import pandas as pd
    from sklearn.preprocessing import MinMaxScaler, RobustScaler, StandardScaler


class _Scale(BaseStep):
    """Apprend une échelle par colonne sur les seules données d'entraînement."""

    def __init__(self, method: str = "standard", columns: str = "") -> None:
        names = [name.strip() for name in columns.split(",") if name.strip()]
        if columns.strip() and not names:
            raise InvalidParamsError("Indiquez les noms des colonnes à mettre à l'échelle.")
        self.columns = list(dict.fromkeys(names))
        self.method = method
        self.selected: list[str] | None = None
        self.scaler: StandardScaler | MinMaxScaler | RobustScaler | None = None

    def _check_columns(self, df: pd.DataFrame, columns: list[str] | None) -> list[str]:
        numeric = df.select_dtypes(include="number", exclude=["timedelta", "complex"]).columns
        if columns is None:
            columns = list(numeric)
        for name in columns:
            if name not in df.columns:
                raise DataValidationError(f"Colonne introuvable : {name}")
            if name not in numeric:
                raise DataValidationError(f"La colonne {name} doit être numérique.")
            if np.isinf(df[name]).any():
                raise DataValidationError(f"La colonne {name} contient une valeur infinie.")
        return columns

    def fit(self, df: pd.DataFrame) -> _Scale:
        from sklearn.preprocessing import MinMaxScaler, RobustScaler, StandardScaler

        self.selected = None
        self.scaler = None
        scalers = {"standard": StandardScaler, "minmax": MinMaxScaler, "robust": RobustScaler}
        if self.method not in scalers:
            raise InvalidParamsError(f"Méthode de mise à l'échelle inconnue : {self.method}")
        columns = self._check_columns(df, self.columns or None)
        for name in columns:
            if df[name].isna().all():
                raise DataValidationError(f"Aucune valeur connue dans la colonne {name}.")
        if columns:
            self.scaler = scalers[self.method]().fit(df[columns])
        self.selected = columns
        return self

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        if self.selected is None:
            raise RuntimeError("Appeler fit() avant transform().")
        self._check_columns(df, self.selected)
        result = df.copy()
        if self.scaler is not None and not df.empty:
            result[self.selected] = self.scaler.transform(df[self.selected])
        return result


@register(
    "preprocessing",
    "scale",
    "Mettre à l'échelle",
    description="Rend les variables numériques comparables.",
    implemented=True,
    params=(
        Param("method", "choice", "standard", "Méthode", choices=("standard", "minmax", "robust")),
        Param(
            "columns", "str", "", "Colonnes", help="Noms séparés par des virgules. Vide = toutes."
        ),
    ),
)
def scale(**params: Any) -> Any:
    return _Scale(**params)
