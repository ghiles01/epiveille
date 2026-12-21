"""Recette de prétraitement : une suite d'étapes enregistrable et rejouable.

La recette est apprise (fit) sur les données d'entraînement SEULEMENT, puis appliquée
telle quelle (transform) au test et aux nouvelles données. Elle est enregistrée avec
le modèle : c'est ce qui permet le réentraînement automatique.
"""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from epiveille_ml.core import registry
from epiveille_ml.core.errors import DataValidationError

if TYPE_CHECKING:
    import pandas as pd


@dataclass
class RecipeStep:
    """Une étape : la clé d'une étape du registre (famille "preprocessing") et ses réglages."""

    key: str
    params: dict[str, Any] = field(default_factory=dict)


@dataclass
class Recipe:
    steps: list[RecipeStep] = field(default_factory=list)
    _fitted: list[Any] = field(default_factory=list, init=False, repr=False)
    _fitted_steps: list[RecipeStep] | None = field(default_factory=list, init=False, repr=False)

    def fit(self, df: pd.DataFrame) -> Recipe:
        """Apprend chaque étape, dans l'ordre, sur les données d'entraînement."""
        self.fit_resample(df)
        return self

    def fit_resample(self, df: pd.DataFrame) -> pd.DataFrame:
        """Apprend la recette et renvoie le tableau d'entraînement, équilibrage compris."""
        # Une erreur en cours d'apprentissage invalide aussi l'ancienne recette.
        self._fitted_steps = None
        self._fitted = []
        steps = deepcopy(self.steps)
        fitted = []
        current = df if steps else df.copy()
        for step in steps:
            instance = registry.create("preprocessing", step.key, **step.params)
            if hasattr(instance, "fit_resample"):
                current = instance.fit_resample(current)
            else:
                instance.fit(current)
                current = instance.transform(current)
            fitted.append(instance)
        self._fitted = fitted
        self._fitted_steps = steps
        return current

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        """Applique les étapes déjà apprises."""
        if self._fitted_steps != self.steps:
            raise RuntimeError("Appeler fit() d'abord, sur les données d'entraînement.")
        current = df if self._fitted else df.copy()
        for instance in self._fitted:
            current = instance.transform(current)
        return current

    def to_dict(self) -> dict[str, Any]:
        """Forme enregistrable en JSON (base de données, MLflow)."""
        return {"steps": [{"key": s.key, "params": deepcopy(s.params)} for s in self.steps]}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Recipe:
        if not isinstance(data, dict) or not isinstance(data.get("steps"), list):
            raise DataValidationError("La recette doit contenir une liste « steps ».")

        steps = []
        for position, item in enumerate(data["steps"], start=1):
            if not isinstance(item, dict):
                raise DataValidationError(f"L'étape {position} doit être un objet.")
            key = item.get("key")
            if not isinstance(key, str) or not key.strip():
                raise DataValidationError(f"La clé de l'étape {position} est absente ou invalide.")
            params = item.get("params", {})
            if not isinstance(params, dict):
                raise DataValidationError(f"Les paramètres de l'étape {position} sont invalides.")
            steps.append(RecipeStep(key, deepcopy(params)))
        return cls(steps=steps)
