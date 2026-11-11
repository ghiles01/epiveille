"""Demande d'analyse envoyée par le backend."""

from typing import Any

from epiveille_ml.api.schemas.common import ApiModel


class AnalysisRequest(ApiModel):
    analysis_id: int
    family: str
    algorithm: str
    params: dict[str, Any] = {}
    dataset_id: int
    dataset_version: int
    recipe: dict[str, Any] | None = None
    target: str | None = None


class JobOut(ApiModel):
    job_id: str
    status: str
