"""Modèles enregistrés, champion et challenger. (Lot 3)"""

from typing import Any

from fastapi import APIRouter

from epiveille_ml.core.errors import NotImplementedYet

router = APIRouter(prefix="/models", tags=["modèles"])


@router.get("")
def list_models() -> list[dict[str, Any]]:
    raise NotImplementedYet("Liste des modèles", "lot 3")


@router.post("/{name}/promote")
def promote(name: str, version: int) -> dict[str, Any]:
    raise NotImplementedYet("Mise en service d'un modèle", "lot 3")
