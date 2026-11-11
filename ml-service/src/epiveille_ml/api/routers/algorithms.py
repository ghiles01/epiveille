"""Liste des algorithmes du registre (utilisée par le backend et l'interface)."""

from fastapi import APIRouter

from epiveille_ml.api.schemas.algorithms import AlgorithmOut
from epiveille_ml.core import registry
from epiveille_ml.core.registry import Family

router = APIRouter(prefix="/algorithms", tags=["algorithmes"])


@router.get("", response_model=list[AlgorithmOut])
def list_algorithms(family: Family | None = None) -> list[AlgorithmOut]:
    return [AlgorithmOut.from_info(info) for info in registry.list_algorithms(family)]
