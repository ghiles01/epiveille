"""Sélection de variables. (Lot 2)"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import numpy as np

from epiveille_ml.core import registry
from epiveille_ml.core.errors import DataValidationError, InvalidParamsError
from epiveille_ml.core.registry import Param, register
from epiveille_ml.preprocessing.steps.base import BaseStep

if TYPE_CHECKING:
    import pandas as pd


class _Selection(BaseStep):
    """Applique les exclusions apprises sans recalculer les statistiques."""

    def __init__(self, threshold: float) -> None:
        self.threshold = threshold
        self.excluded: list[str] | None = None

    def _training_data(self, df: pd.DataFrame) -> pd.DataFrame:
        self.excluded = None
        numeric = df.select_dtypes(include="number", exclude=["timedelta", "complex"])
        for name in numeric:
            if np.isinf(numeric[name]).any():
                raise DataValidationError(f"La colonne {name} contient une valeur infinie.")
        return numeric

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        if self.excluded is None:
            raise RuntimeError("Appeler fit() avant transform().")
        return df.drop(columns=self.excluded, errors="ignore")


class _VarianceThreshold(_Selection):
    """Écarte les variables de variance inférieure ou égale au seuil."""

    def fit(self, df: pd.DataFrame) -> _VarianceThreshold:
        numeric = self._training_data(df)
        excluded = []
        for name in numeric:
            values = numeric[name].dropna()
            if values.empty:
                raise DataValidationError(f"Aucune valeur connue dans la colonne {name}.")
            # Une constante décimale peut avoir une variance légèrement positive par arrondi.
            if values.nunique() == 1 or values.var(ddof=0) <= self.threshold:
                excluded.append(name)
        self.excluded = excluded
        return self


class _CorrelationFilter(_Selection):
    """Privilégie la première variable rencontrée dans l'ordre des colonnes."""

    def fit(self, df: pd.DataFrame) -> _CorrelationFilter:
        numeric = self._training_data(df)
        correlations = numeric.corr(method="pearson", min_periods=2).abs()
        kept = []
        excluded = []
        for name in numeric:
            # Une variable déjà exclue ne doit plus influencer la sélection.
            if any(correlations.at[name, other] > self.threshold for other in kept):
                excluded.append(name)
            else:
                kept.append(name)
        self.excluded = excluded
        return self


class _ModelImportance(BaseStep):
    """Sélectionne les variables les plus importantes d'une forêt entraînée sur la cible."""

    def __init__(self, target: str, task: str = "classification", top_k: int = 20) -> None:
        if not target.strip():
            raise InvalidParamsError("Indiquez la variable cible.")
        self.target = target
        self.task = task
        self.top_k = top_k
        self.selected: list[str] | None = None

    def fit(self, df: pd.DataFrame) -> _ModelImportance:
        from pandas.api.types import is_bool_dtype, is_numeric_dtype

        self.selected = None
        if self.target not in df.columns:
            raise DataValidationError(f"Colonne cible introuvable : {self.target}")
        y = df[self.target]
        if y.isna().any():
            raise DataValidationError("La cible contient des valeurs manquantes.")
        if self.task == "regression" and (not is_numeric_dtype(y) or is_bool_dtype(y)):
            raise DataValidationError("En régression, la cible doit être numérique.")
        if is_numeric_dtype(y) and np.isinf(y).any():
            raise DataValidationError("La cible contient une valeur infinie.")
        if y.nunique() < 2:
            raise DataValidationError("La cible doit contenir au moins deux valeurs distinctes.")

        features = df.drop(columns=[self.target])
        if features.empty:
            raise DataValidationError("Il faut au moins une variable explicative.")
        for name in features:
            values = features[name]
            if not is_numeric_dtype(values):
                raise DataValidationError(f"Encodez la colonne non numérique {name}.")
            if values.isna().any():
                raise DataValidationError(f"Complétez les valeurs manquantes dans {name}.")
            if np.isinf(values).any():
                raise DataValidationError(f"La colonne {name} contient une valeur infinie.")

        model = registry.create(self.task, "random_forest", n_estimators=100, random_state=42)
        try:
            model.fit(features, y)
        except ValueError as exc:
            raise DataValidationError(
                f"Vérifiez la cible {self.target} et les données pour la {self.task}."
            ) from exc
        # Le tri stable départage les importances égales dans l'ordre des colonnes.
        ranking = np.argsort(-model.feature_importances_, kind="stable")
        self.selected = features.columns[ranking[: self.top_k]].tolist()
        return self

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        if self.selected is None:
            raise RuntimeError("Appeler fit() avant transform().")
        missing = [name for name in self.selected if name not in df.columns]
        if missing:
            raise DataValidationError(f"Variables sélectionnées absentes : {', '.join(missing)}")
        columns = self.selected.copy()
        if self.target in df.columns:
            columns.append(self.target)
        return df[columns].copy()


@register(
    "preprocessing",
    "variance_threshold",
    "Retirer les variables presque constantes",
    description="Supprime les colonnes qui varient trop peu.",
    implemented=True,
    params=(Param("threshold", "float", 0.0, "Variance minimale", min=0.0),),
)
def variance_threshold(**params: Any) -> Any:
    return _VarianceThreshold(**params)


@register(
    "preprocessing",
    "correlation_filter",
    "Retirer les variables trop corrélées",
    description="Garde une seule colonne par groupe très corrélé.",
    implemented=True,
    params=(Param("threshold", "float", 0.95, "Corrélation maximale", min=0.5, max=1.0),),
)
def correlation_filter(**params: Any) -> Any:
    return _CorrelationFilter(**params)


@register(
    "preprocessing",
    "model_importance",
    "Garder les variables importantes",
    description="Garde les variables les plus utiles à un modèle.",
    implemented=True,
    params=(
        Param("top_k", "int", 20, "Nombre de variables", min=1),
        Param("target", "str", "", "Variable cible"),
        Param(
            "task",
            "choice",
            "classification",
            "Type de problème",
            choices=("classification", "regression"),
        ),
    ),
)
def model_importance(**params: Any) -> Any:
    return _ModelImportance(**params)
