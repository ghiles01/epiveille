"""Valeurs aberrantes. (Lot 2)"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import numpy as np

from epiveille_ml.core.errors import DataValidationError, InvalidParamsError
from epiveille_ml.core.registry import Param, register
from epiveille_ml.preprocessing.steps.base import BaseStep

if TYPE_CHECKING:
    import pandas as pd


class _Outliers(BaseStep):
    """Apprend les bornes par colonne avant de les appliquer aux nouvelles données."""

    def __init__(
        self, method: str = "iqr", factor: float = 1.5, action: str = "clip", columns: str = ""
    ) -> None:
        names = [name.strip() for name in columns.split(",") if name.strip()]
        if columns.strip() and not names:
            raise InvalidParamsError("Indiquez les noms des colonnes à traiter.")
        self.columns = list(dict.fromkeys(names))
        self.method = method
        self.factor = factor
        self.action = action
        self.bounds: dict[str, tuple[float, float]] | None = None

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
            if self.action == "flag" and f"{name}_outlier" in df.columns:
                raise DataValidationError(f"La colonne {name}_outlier existe déjà.")
        return columns

    def fit(self, df: pd.DataFrame) -> _Outliers:
        self.bounds = None
        bounds = {}
        for name in self._check_columns(df, self.columns or None):
            values = df[name].dropna()
            if values.empty:
                raise DataValidationError(f"Aucune valeur connue dans la colonne {name}.")
            if self.method == "iqr":
                q1, q3 = values.quantile([0.25, 0.75])
                margin = self.factor * (q3 - q1)
                bounds[name] = (q1 - margin, q3 + margin)
            else:
                mean = values.mean()
                margin = self.factor * values.std(ddof=0)
                # Sans dispersion, le z-score est indéfini.
                bounds[name] = (mean - margin, mean + margin) if margin else (-np.inf, np.inf)
        self.bounds = bounds
        return self

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        if self.bounds is None:
            raise RuntimeError("Appeler fit() avant transform().")
        self._check_columns(df, list(self.bounds))
        result = df.copy()
        remove = np.zeros(len(df), dtype=bool)
        for name, (lower, upper) in self.bounds.items():
            series = df[name]
            mask = (series.notna() & ~series.between(lower, upper)).to_numpy(dtype=bool)
            if self.action == "remove":
                remove |= mask
            elif self.action == "flag":
                result[f"{name}_outlier"] = mask
            elif mask.any():
                # Une borne fractionnaire doit aussi pouvoir remplacer un entier nullable.
                result[name] = series.astype(float).clip(lower, upper)
        return result.iloc[~remove] if self.action == "remove" else result


@register(
    "preprocessing",
    "outliers",
    "Traiter les valeurs aberrantes",
    description="Repère les valeurs extrêmes et les traite.",
    implemented=True,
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
    return _Outliers(**params)
