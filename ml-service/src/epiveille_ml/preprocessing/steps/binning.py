"""Découpage en classes, nécessaire aux règles d'association. (Lot 2)"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from epiveille_ml.core.errors import DataValidationError, InvalidParamsError
from epiveille_ml.core.registry import Param, register
from epiveille_ml.preprocessing.steps.base import BaseStep


class _Discretize(BaseStep):
    """Apprend les seuils par colonne ou utilise ceux fournis par l'utilisateur."""

    def __init__(
        self,
        method: str = "equal_frequency",
        bins: int = 3,
        labels: str = "bas,moyen,élevé",
        columns: str = "",
        thresholds: str = "",
    ) -> None:
        names = [name.strip() for name in columns.split(",") if name.strip()]
        if columns.strip() and not names:
            raise InvalidParamsError("Indiquez les noms des colonnes à découper.")
        self.columns = list(dict.fromkeys(names))
        self.method = method
        self.thresholds: list[float] = []
        if method == "custom":
            try:
                self.thresholds = [float(value) for value in thresholds.split(",")]
            except ValueError as exc:
                raise InvalidParamsError("Indiquez des seuils numériques.") from exc
            if not np.isfinite(self.thresholds).all():
                raise InvalidParamsError("Les seuils doivent être finis.")
            if self.thresholds != sorted(set(self.thresholds)):
                raise InvalidParamsError("Les seuils doivent être strictement croissants.")
            bins = len(self.thresholds) + 1
        if not 2 <= bins <= 20:
            raise InvalidParamsError("Le nombre de classes doit être compris entre 2 et 20.")
        self.bins = bins
        self.labels = [label.strip() for label in labels.split(",")]
        if len(self.labels) != bins or not all(self.labels) or len(set(self.labels)) != bins:
            raise InvalidParamsError(f"Indiquez {bins} noms de classes distincts et non vides.")
        self.edges: dict[str, list[float]] | None = None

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

    def fit(self, df: pd.DataFrame) -> _Discretize:
        self.edges = None
        edges = {}
        for name in self._check_columns(df, self.columns or None):
            thresholds = self.thresholds
            if self.method != "custom":
                values = df[name].dropna()
                if values.nunique() < 2:
                    raise DataValidationError(f"Pas assez de valeurs distinctes dans {name}.")
                if self.method == "equal_width":
                    limits = np.linspace(values.min(), values.max(), self.bins + 1)
                else:
                    limits = values.quantile(np.linspace(0, 1, self.bins + 1)).to_numpy()
                thresholds = limits[1:-1].tolist()
                if len(set(thresholds)) != len(thresholds):
                    raise DataValidationError(
                        f"Seuils identiques pour {name}. Réduisez le nombre de classes."
                    )
            # Les valeurs hors de la plage d'entraînement restent dans les classes extrêmes.
            edges[name] = [-np.inf, *thresholds, np.inf]
        self.edges = edges
        return self

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        if self.edges is None:
            raise RuntimeError("Appeler fit() avant transform().")
        self._check_columns(df, list(self.edges))
        result = df.copy()
        for name, edges in self.edges.items():
            result[name] = pd.cut(df[name], bins=edges, labels=self.labels, right=True)
        return result


@register(
    "preprocessing",
    "discretize",
    "Découper en classes",
    description="Transforme un nombre en classes (bas, moyen, élevé).",
    implemented=True,
    params=(
        Param(
            "method",
            "choice",
            "equal_frequency",
            "Méthode",
            choices=("equal_width", "equal_frequency", "custom"),
        ),
        Param("bins", "int", 3, "Nombre de classes", min=2, max=20),
        Param("labels", "str", "bas,moyen,élevé", "Noms des classes"),
        Param(
            "thresholds",
            "str",
            "",
            "Seuils personnalisés",
            help="Pour custom uniquement. Exemple : 100,300 pour trois classes.",
        ),
        Param(
            "columns", "str", "", "Colonnes", help="Noms séparés par des virgules. Vide = toutes."
        ),
    ),
)
def discretize(**params: Any) -> Any:
    return _Discretize(**params)
