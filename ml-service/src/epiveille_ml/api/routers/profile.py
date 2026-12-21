"""Profil et statistiques d'un jeu de données. (Lot 1)"""

from typing import Any

from fastapi import APIRouter

from epiveille_ml.api.schemas.profile import ProfileOut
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
