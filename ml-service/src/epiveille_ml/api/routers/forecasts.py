"""Prévisions calculées par le cycle hebdomadaire. (Lot 3)"""

from typing import Any

from fastapi import APIRouter

from epiveille_ml.core.errors import NotImplementedYet

router = APIRouter(prefix="/forecasts", tags=["prévisions"])


@router.get("")
def latest(region: str | None = None) -> list[dict[str, Any]]:
    raise NotImplementedYet("Dernières prévisions", "lot 3")
