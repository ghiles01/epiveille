"""Profil et statistiques d'un jeu de données. (Lot 1)"""

from typing import Any

from fastapi import APIRouter

from epiveille_ml.core.errors import NotImplementedYet

router = APIRouter(prefix="/datasets", tags=["exploration"])


@router.get("/{dataset_id}/versions/{version}/profile")
def profile(dataset_id: int, version: int) -> dict[str, Any]:
    raise NotImplementedYet("Profil d'un jeu de données", "lot 1")
