"""Explications d'un modèle ou d'une prédiction. (Lot 2)"""

from typing import Any

from fastapi import APIRouter

from epiveille_ml.core.errors import NotImplementedYet

router = APIRouter(prefix="/explain", tags=["explicabilité"])


@router.post("")
def explain(body: dict[str, Any]) -> dict[str, Any]:
    """body : {"model": "nom", "version": 3, "method": "shap", "params": {...}, "rows": [...]}"""
    raise NotImplementedYet("Explications", "lot 2")
