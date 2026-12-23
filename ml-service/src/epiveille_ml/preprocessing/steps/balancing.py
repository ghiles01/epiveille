"""Équilibrage des classes. (Lot 2)"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from epiveille_ml.core.errors import DataValidationError, InvalidParamsError
from epiveille_ml.core.registry import Param, register
from epiveille_ml.preprocessing.steps.base import BaseStep


class _Balance(BaseStep):
    """Rééchantillonne uniquement les observations d'entraînement."""

    def __init__(self, target: str = "", method: str = "smote") -> None:
        if not target.strip():
            raise InvalidParamsError("Indiquez la variable cible à équilibrer.")
        self.target = target
        self.method = method

    def fit_resample(self, df: pd.DataFrame) -> pd.DataFrame:
        """Équilibre les classes sans modifier les données originales."""
        from imblearn.over_sampling import SMOTE, RandomOverSampler
        from imblearn.under_sampling import RandomUnderSampler
        from sklearn.utils.multiclass import type_of_target

        if self.target not in df.columns:
            raise DataValidationError(f"Colonne cible introuvable : {self.target}")
        y = df[self.target]
        if y.isna().any():
            raise DataValidationError("La cible contient des valeurs manquantes.")
        if pd.api.types.is_numeric_dtype(y) and np.isinf(y).any():
            raise DataValidationError("La cible contient une valeur infinie.")
        if type_of_target(y) not in ("binary", "multiclass"):
            raise DataValidationError("L'équilibrage exige une cible de classification.")
        codes, classes = pd.factorize(y)
        counts = np.bincount(codes)
        if len(counts) < 2:
            raise DataValidationError("La cible doit contenir au moins deux classes.")
        if counts.min() == counts.max():
            return df.copy()

        if self.method in ("oversample", "undersample"):
            # Tirer les positions préserve les types des colonnes et les valeurs manquantes.
            sampler = RandomOverSampler if self.method == "oversample" else RandomUnderSampler
            positions = np.arange(len(df)).reshape(-1, 1)
            sampled, _ = sampler(random_state=42).fit_resample(positions, codes)
            return df.iloc[sampled.ravel()].reset_index(drop=True)

        features = df.drop(columns=[self.target])
        if features.empty:
            raise DataValidationError("SMOTE exige au moins une variable explicative.")
        if counts.min() < 2:
            raise DataValidationError("SMOTE exige au moins deux observations par classe.")
        numeric = features.select_dtypes(include="number", exclude=["timedelta", "complex"])
        for name in features:
            if name not in numeric:
                raise DataValidationError(f"SMOTE exige une colonne numérique : {name}.")
            if features[name].isna().any() or np.isinf(features[name]).any():
                raise DataValidationError(f"SMOTE exige des valeurs finies dans {name}.")

        # L'interpolation peut produire des fractions, même pour des entrées entières.
        smote = SMOTE(random_state=42, k_neighbors=min(5, int(counts.min()) - 1))
        values, labels = smote.fit_resample(features.to_numpy(dtype=float), codes)
        result = pd.DataFrame(values, columns=features.columns)
        result[self.target] = pd.Series(classes.take(labels), dtype=y.dtype)
        return result[df.columns]

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        """Conserve toutes les lignes du test et des nouvelles données, même sans cible."""
        return df.copy()


@register(
    "preprocessing",
    "balance",
    "Équilibrer les classes",
    description="Corrige un jeu de données où une classe est rare.",
    implemented=True,
    params=(
        Param(
            "method", "choice", "smote", "Méthode", choices=("oversample", "undersample", "smote")
        ),
        Param("target", "str", "", "Variable à prédire"),
    ),
)
def balance(**params: Any) -> Any:
    return _Balance(**params)
