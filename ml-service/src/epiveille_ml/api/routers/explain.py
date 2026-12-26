"""Explications d'un modèle entraîné dans l'atelier. (Lot 2, codé en T7)

    POST /training -> modelId -> POST /explain {modelId, method, params, rows}

Les lignes expliquées sont les premières de la partie test, après la recette : ce que le
modèle n'a pas vu pendant l'entraînement. Les méthodes sont celles du registre (famille
"explain", dossier explain/). Route en def : FastAPI la lance dans un thread à part.
"""

import inspect
from typing import Any

from fastapi import APIRouter

from epiveille_ml.api.schemas.explain import ExplainRequest, ExplainResult
from epiveille_ml.core import registry
from epiveille_ml.explain._common import plain
from epiveille_ml.ml.supervised import store

router = APIRouter(prefix="/explain", tags=["explicabilité"])


@router.post("", response_model=ExplainResult)
def explain(request: ExplainRequest) -> ExplainResult:
    """Explique un modèle de l'atelier avec une méthode du registre (famille « explain »)."""
    # La méthode d'abord : inconnue (404), mal réglée (422) ou pas codée (501).
    method = registry.create("explain", request.method, **request.params)
    trained = store.get(request.model_id)

    X = trained.X_test.head(request.rows)
    y = trained.y_test.loc[X.index]
    context: dict[str, Any] = {"y": y, "background": trained.X_train, "task": trained.family}
    # Chaque méthode ne reçoit que ce qu'elle demande (guide 06 : y=None, etc.).
    accepted = inspect.signature(method.explain).parameters
    result = method.explain(
        trained.model, X, **{name: value for name, value in context.items() if name in accepted}
    )
    return ExplainResult(
        model_id=trained.model_id,
        method=request.method,
        family=trained.family,
        algorithm=trained.algorithm,
        target=trained.target,
        rows=len(X),
        features=[str(col) for col in X.columns],
        sample=[
            {str(col): plain(value) for col, value in row.items()}
            for row in X.to_dict(orient="records")
        ],
        actual=[plain(value) for value in y.tolist()],
        result=result,
    )
