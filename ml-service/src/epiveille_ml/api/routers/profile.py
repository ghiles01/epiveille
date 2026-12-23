"""Profil et statistiques d'un jeu de données. (Lot 1)"""

from typing import Any

import pandas as pd
from fastapi import APIRouter

from epiveille_ml.api.schemas.profile import (
    ChartKind,
    ChartOut,
    CorrelationMatrixOut,
    CorrelationMethod,
    FilterRequest,
    ProfileOut,
    TargetCorrelationsOut,
)
from epiveille_ml.exploration.charts import chart_data
from epiveille_ml.exploration.correlations import correlation_matrix, target_correlations
from epiveille_ml.exploration.filtering import apply_filters
from epiveille_ml.exploration.profiling import profile_dataset
from epiveille_ml.exploration.statistics import describe_columns
from epiveille_ml.exploration.warnings import detect_warnings
from epiveille_ml.storage.files import load_dataset

router = APIRouter(prefix="/datasets", tags=["exploration"])


def _filtered(dataset_id: int, version: int, request: FilterRequest) -> pd.DataFrame:
    """Conserve la distinction entre borne absente et borne explicitement nulle."""
    df = load_dataset(dataset_id, version)
    if not request.filters:
        return df
    return apply_filters(df, [rule.model_dump(exclude_unset=True) for rule in request.filters])


@router.get(
    "/{dataset_id}/versions/{version}/profile",
    response_model=ProfileOut,
    response_model_exclude_unset=True,
)
def profile(dataset_id: int, version: int) -> dict[str, Any]:
    return _profile(load_dataset(dataset_id, version))


def _profile(df: pd.DataFrame) -> dict[str, Any]:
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
    return _target(load_dataset(dataset_id, version), target)


def _target(df: pd.DataFrame, target: str) -> TargetCorrelationsOut:
    return TargetCorrelationsOut(
        target=target, method="pearson", correlations=target_correlations(df, target)
    )


@router.post(
    "/{dataset_id}/versions/{version}/profile",
    response_model=ProfileOut,
    response_model_exclude_unset=True,
)
def filtered_profile(dataset_id: int, version: int, request: FilterRequest) -> dict[str, Any]:
    """Calcule profil, statistiques et avertissements sur les lignes sélectionnées."""
    return _profile(_filtered(dataset_id, version, request))


@router.post("/{dataset_id}/versions/{version}/charts", response_model=ChartOut)
def filtered_chart(
    dataset_id: int,
    version: int,
    request: FilterRequest,
    kind: ChartKind,
    x: str,
    y: str | None = None,
) -> dict[str, Any]:
    """Filtre avant le calcul des points, des intervalles ou des effectifs."""
    return chart_data(_filtered(dataset_id, version, request), kind, x, y)


@router.post("/{dataset_id}/versions/{version}/correlations", response_model=CorrelationMatrixOut)
def filtered_correlations(
    dataset_id: int, version: int, request: FilterRequest, method: CorrelationMethod = "pearson"
) -> dict[str, Any]:
    """Calcule les coefficients et effectifs communs après filtrage."""
    return correlation_matrix(_filtered(dataset_id, version, request), method)


@router.post(
    "/{dataset_id}/versions/{version}/correlations/target", response_model=TargetCorrelationsOut
)
def filtered_target(
    dataset_id: int, version: int, request: FilterRequest, target: str
) -> TargetCorrelationsOut:
    """Calcule les corrélations à la cible sur la sélection."""
    return _target(_filtered(dataset_id, version, request), target)
