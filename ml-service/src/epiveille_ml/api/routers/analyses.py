"""Lancement des analyses de l'atelier, exécutées par le worker. (Lots 2, 4)"""

from fastapi import APIRouter

from epiveille_ml.api.schemas.analyses import AnalysisRequest, JobOut
from epiveille_ml.core.errors import NotImplementedYet

router = APIRouter(prefix="/analyses", tags=["analyses"])


@router.post("", response_model=JobOut, status_code=202)
def launch(request: AnalysisRequest) -> JobOut:
    """Lance le flow analysis-job (run_deployment de Prefect) et renvoie son identifiant."""
    raise NotImplementedYet("Lancement d'une analyse", "lots 2, 4")
