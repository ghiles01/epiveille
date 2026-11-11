"""État d'une tâche de fond (flow Prefect). (Lot 3)"""

from fastapi import APIRouter

from epiveille_ml.api.schemas.analyses import JobOut
from epiveille_ml.core.errors import NotImplementedYet

router = APIRouter(prefix="/jobs", tags=["tâches"])


@router.get("/{job_id}", response_model=JobOut)
def status(job_id: str) -> JobOut:
    raise NotImplementedYet("État d'une tâche", "lot 3")
