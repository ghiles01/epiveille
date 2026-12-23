"""Réduction de dimension. (Lot 2)"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import numpy as np
import pandas as pd

from epiveille_ml.core.errors import DataValidationError, InvalidParamsError
from epiveille_ml.core.registry import Param, register
from epiveille_ml.preprocessing.steps.base import BaseStep

if TYPE_CHECKING:
    from sklearn.decomposition import PCA


class _PCA(BaseStep):
    """Remplace les variables choisies par les axes appris sur l'entraînement."""

    def __init__(self, n_components: int = 2, columns: str = "") -> None:
        names = [name.strip() for name in columns.split(",") if name.strip()]
        if columns.strip() and not names:
            raise InvalidParamsError("Indiquez les noms des colonnes à transformer.")
        self.columns = list(dict.fromkeys(names))
        self.n_components = n_components
        self.axes = [f"PC{i}" for i in range(1, n_components + 1)]
        self.model: PCA | None = None
        self.selected: list[str] = []

    def _values(self, df: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
        numeric = df.select_dtypes(include="number", exclude=["timedelta", "complex"])
        for name in columns:
            if name not in df.columns:
                raise DataValidationError(f"Colonne introuvable : {name}")
            if name not in numeric:
                raise DataValidationError(f"La colonne {name} doit être numérique.")
            if df[name].isna().any():
                raise DataValidationError(f"Complétez les valeurs manquantes dans {name}.")
            if np.isinf(df[name]).any():
                raise DataValidationError(f"La colonne {name} contient une valeur infinie.")
        for axis in self.axes:
            if axis in df.columns and axis not in columns:
                raise DataValidationError(f"La colonne {axis} existe déjà.")
        return df[columns]

    def fit(self, df: pd.DataFrame) -> _PCA:
        from sklearn.decomposition import PCA

        self.model = None
        columns = self.columns or list(
            df.select_dtypes(include="number", exclude=["timedelta", "complex"]).columns
        )
        if not columns:
            raise DataValidationError("L'ACP exige au moins une colonne numérique.")
        values = self._values(df, columns)
        if len(values) < 2:
            raise DataValidationError("L'ACP exige au moins deux observations.")
        maximum = min(values.shape)
        if self.n_components > maximum:
            raise DataValidationError(f"L'ACP accepte au maximum {maximum} axes sur ce tableau.")
        if values.nunique().max() == 1:
            raise DataValidationError("Toutes les colonnes sélectionnées sont constantes.")
        self.model = PCA(n_components=self.n_components, random_state=42).fit(values)
        self.selected = columns
        return self

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        if self.model is None:
            raise RuntimeError("Appeler fit() avant transform().")
        values = self._values(df, self.selected)
        result = df.drop(columns=self.selected)
        if values.empty:
            return result.reindex(columns=[*result.columns, *self.axes])
        result[self.axes] = self.model.transform(values)
        return result


@register(
    "preprocessing",
    "pca",
    "Analyse en composantes principales",
    description="Résume les variables en quelques axes.",
    implemented=True,
    params=(
        Param("n_components", "int", 2, "Nombre d'axes", min=1, max=50),
        Param(
            "columns",
            "str",
            "",
            "Colonnes",
            help="Noms séparés par des virgules. Vide = toutes les colonnes numériques.",
        ),
    ),
)
def pca(**params: Any) -> Any:
    return _PCA(**params)
