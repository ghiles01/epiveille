"""Aperçu d'une recette de prétraitement (avant / après). (Lot 2)"""

from typing import Any

from fastapi import APIRouter

from epiveille_ml.core.errors import NotImplementedYet

router = APIRouter(prefix="/preprocessing", tags=["prétraitement"])


@router.post("/preview")
def preview(body: dict[str, Any]) -> dict[str, Any]:
    """body : {"datasetId", "version", "recipe": {"steps": [...]}, "rows": 20}"""
    raise NotImplementedYet("Aperçu du prétraitement", "lot 2")
