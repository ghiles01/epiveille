"""Configuration de la recette et aperçu temporaire des tableaux avant et après."""

from __future__ import annotations

import math
from datetime import date
from typing import TYPE_CHECKING

from pydantic import Field

from epiveille_ml.api.schemas.common import ApiModel

if TYPE_CHECKING:
    import pandas as pd


class RecipeStepIn(ApiModel):
    """Clé du registre et paramètres de l'étape, sans état appris."""

    key: str = Field(min_length=1)
    params: dict[str, str | int | float | bool | None] = Field(default_factory=dict)


class RecipeIn(ApiModel):
    """Étapes dans leur ordre d'exécution."""

    steps: list[RecipeStepIn]


class PreviewRequest(ApiModel):
    """La limite de lignes porte uniquement sur l'affichage."""

    dataset_id: int = Field(gt=0, strict=True)
    version: int = Field(gt=0, strict=True)
    recipe: RecipeIn
    rows: int = Field(default=20, ge=1, le=100, strict=True)


class PreviewTableOut(ApiModel):
    """Effectifs du tableau complet et premières lignes dans l'ordre des colonnes."""

    row_count: int
    column_count: int
    missing_count: int
    columns: list[str]
    rows: list[list[str | int | float | bool | None]]

    @classmethod
    def from_frame(cls, df: pd.DataFrame, limit: int) -> PreviewTableOut:
        """Convertit uniquement les cellules affichées en valeurs compatibles avec JSON."""
        sample = df.head(limit).astype(object)
        sample = sample.where(sample.notna(), None)
        rows = sample.to_numpy().tolist()
        for row in rows:
            for index, value in enumerate(row):
                if isinstance(value, float) and not math.isfinite(value):
                    row[index] = None
                elif isinstance(value, date):
                    row[index] = value.isoformat()
        return cls(
            row_count=len(df),
            column_count=len(df.columns),
            missing_count=int(df.isna().sum().sum()),
            columns=df.columns.tolist(),
            rows=rows,
        )


class PreviewOut(ApiModel):
    """Aperçu de la version originale et du résultat temporaire de la recette."""

    before: PreviewTableOut
    after: PreviewTableOut
