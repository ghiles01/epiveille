"""Aperçu d'une recette de prétraitement (avant / après). (Lot 2)"""

from fastapi import APIRouter

from epiveille_ml.api.schemas.preprocessing import PreviewOut, PreviewRequest, PreviewTableOut
from epiveille_ml.core.errors import InvalidParamsError
from epiveille_ml.preprocessing.recipe import Recipe
from epiveille_ml.storage.files import load_dataset

router = APIRouter(prefix="/preprocessing", tags=["prétraitement"])


@router.post("/preview", response_model=PreviewOut)
def preview(body: PreviewRequest) -> PreviewOut:
    """body : {"datasetId", "version", "recipe": {"steps": [...]}, "rows": 20}"""
    recipe = Recipe.from_dict(body.recipe.model_dump())
    for step in recipe.steps:
        # Ces arguments sont déjà fournis par Recipe à registry.create.
        if {"key", "family"} & step.params.keys():
            raise InvalidParamsError("Les réglages « key » et « family » sont réservés.")

    df = load_dataset(body.dataset_id, body.version)
    before = PreviewTableOut.from_frame(df, body.rows)
    # Simulation locale uniquement. L'entraînement réapprendra sa propre recette après le split.
    result = recipe.fit_resample(df.copy())
    return PreviewOut(before=before, after=PreviewTableOut.from_frame(result, body.rows))
