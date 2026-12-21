"""Profil et statistiques d'un jeu de données. (Lot 1)"""

from typing import Any

from fastapi import APIRouter

from epiveille_ml.api.schemas.profile import (
    ChartKind,
    ChartOut,
    CorrelationMatrixOut,
    CorrelationMethod,
    ProfileOut,
    TargetCorrelationsOut,
)
from epiveille_ml.exploration.charts import chart_data
from epiveille_ml.exploration.correlations import correlation_matrix, target_correlations
from epiveille_ml.exploration.profiling import profile_dataset
from epiveille_ml.exploration.statistics import describe_columns
from epiveille_ml.exploration.warnings import detect_warnings
from epiveille_ml.storage.files import load_dataset

router = APIRouter(prefix="/datasets", tags=["exploration"])


@router.get(
    "/{dataset_id}/versions/{version}/profile",
    response_model=ProfileOut,
    response_model_exclude_unset=True,
)
def profile(dataset_id: int, version: int) -> dict[str, Any]:
    df = load_dataset(dataset_id, version)
    return {
        "profile": profile_dataset(df),
        "statistics": describe_columns(df),
        "warnings": detect_warnings(df),
    }


@router.get("/{dataset_id}/versions/{version}/charts", response_model=ChartOut)
def charts(
    dataset_id: int, version: int, kind: ChartKind, x: str, y: str | None = None
) -> dict[str, Any]:
    """Prépare les données du graphique pour les colonnes choisies."""
    return chart_data(load_dataset(dataset_id, version), kind, x, y)


@router.get("/{dataset_id}/versions/{version}/correlations", response_model=CorrelationMatrixOut)
def correlations(
    dataset_id: int, version: int, method: CorrelationMethod = "pearson"
) -> dict[str, Any]:
    """Calcule les corrélations entre les colonnes numériques."""
    return correlation_matrix(load_dataset(dataset_id, version), method)


@router.get(
    "/{dataset_id}/versions/{version}/correlations/target", response_model=TargetCorrelationsOut
)
def correlations_with_target(dataset_id: int, version: int, target: str) -> TargetCorrelationsOut:
    """Calcule les corrélations de Pearson avec la cible choisie."""
    df = load_dataset(dataset_id, version)
    return TargetCorrelationsOut(
        target=target, method="pearson", correlations=target_correlations(df, target)
    )
