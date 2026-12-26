"""Entraînement supervisé synchrone : l'exemple complet de l'étape 7.

Les routes sont en def (pas async def) : FastAPI les exécute dans un thread à part,
le calcul ne bloque donc pas les autres requêtes.
"""

from fastapi import APIRouter

from epiveille_ml.api.schemas.training import DemoDatasetOut, TrainingRequest, TrainingResult
from epiveille_ml.data import demo
from epiveille_ml.ml.supervised.train import train

router = APIRouter(prefix="/training", tags=["entraînement"])


@router.get("/datasets", response_model=list[DemoDatasetOut])
def list_datasets() -> list[DemoDatasetOut]:
    """Les jeux de démonstration. Les jeux importés viendront de /datasets (lot 1)."""
    result = []
    for dataset in demo.list_demos():
        df = demo.load_demo(dataset.ref)
        # Colonnes explicatives : toutes sauf la cible.
        result.append(DemoDatasetOut.from_demo(dataset, rows=len(df), columns=df.shape[1] - 1))
    return result


@router.post("", response_model=TrainingResult)
def run_training(request: TrainingRequest) -> TrainingResult:
    """Entraîne un algorithme du registre et renvoie ses mesures sur la partie test."""
    outcome = train(
        family=request.family,
        algorithm=request.algorithm,
        dataset=request.dataset,
        target=request.target,
        params=request.params,
        test_size=request.test_size,
        requested_by=request.requested_by,
        recipe=request.recipe.model_dump() if request.recipe else None,
    )
    return TrainingResult.from_outcome(outcome)
