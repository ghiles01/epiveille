"""Explications d'un modèle entraîné dans l'atelier (JSON en camelCase). (T7)"""

from typing import Any

from pydantic import Field

from epiveille_ml.api.schemas.common import ApiModel


class ExplainRequest(ApiModel):
    # modelId renvoyé par POST /training (le run MLflow, ou « local-… »).
    model_id: str = Field(min_length=1, examples=["3f2a9c1e5b7d4e6f8a0b1c2d3e4f5a6b"])
    method: str = Field(min_length=1, examples=["shap"])
    params: dict[str, Any] = Field(default_factory=dict, examples=[{"interactions": False}])
    rows: int = Field(
        50, ge=1, le=500, description="Nombre de lignes de la partie test à expliquer"
    )


class ExplainResult(ApiModel):
    model_id: str
    method: str
    family: str
    algorithm: str
    target: str
    rows: int
    # Les lignes expliquées, après la recette (ce que le modèle a vu), et leur vraie cible.
    features: list[str]
    sample: list[dict[str, Any]]
    actual: list[Any]
    # Forme propre à chaque méthode : voir les fichiers de explain/.
    result: dict[str, Any]
