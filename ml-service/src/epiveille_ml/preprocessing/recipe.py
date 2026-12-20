"""Recette de prétraitement : une suite d'étapes enregistrable et rejouable.

La recette est apprise (fit) sur les données d'entraînement SEULEMENT, puis appliquée
telle quelle (transform) au test et aux nouvelles données. Elle est enregistrée avec
le modèle : c'est ce qui permet le réentraînement automatique.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from epiveille_ml.core import registry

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

    def fit(self, df: pd.DataFrame) -> Recipe:
        """Apprend chaque étape, dans l'ordre, sur les données d'entraînement."""
        self.fit_resample(df)
        return self

    def fit_resample(self, df: pd.DataFrame) -> pd.DataFrame:
        """Apprend la recette et renvoie le tableau d'entraînement, équilibrage compris."""
        self._fitted = []
        current = df
        for step in self.steps:
            instance = registry.create("preprocessing", step.key, **step.params)
            if hasattr(instance, "fit_resample"):
                current = instance.fit_resample(current)
            else:
                instance.fit(current)
                current = instance.transform(current)
            self._fitted.append(instance)
        return current

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        """Applique les étapes déjà apprises."""
        if len(self._fitted) != len(self.steps):
            raise RuntimeError("Appeler fit() d'abord, sur les données d'entraînement.")
        current = df
        for instance in self._fitted:
            current = instance.transform(current)
        return current

    def to_dict(self) -> dict[str, Any]:
        """Forme enregistrable en JSON (base de données, MLflow)."""
        return {"steps": [{"key": s.key, "params": s.params} for s in self.steps]}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Recipe:
        return cls(steps=[RecipeStep(s["key"], dict(s.get("params", {}))) for s in data["steps"]])
