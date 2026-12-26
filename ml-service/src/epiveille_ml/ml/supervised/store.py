"""Les modèles entraînés dans l'atelier, gardés pour les expliquer ensuite. (T7)

Après un entraînement, l'interface demande des explications (SHAP, importance,
contrefactuels) sur CE modèle. Pour éviter de tout recalculer, on garde en mémoire les
derniers modèles entraînés avec leurs données (après la recette de prétraitement).

Si le service a redémarré entre-temps, un modèle enregistré dans MLflow est rechargé :
le modèle depuis le run, et ses données refaites à l'identique (même jeu, même recette,
même séparation, même graine). Un modèle non enregistré (MLflow en panne) est perdu :
il faut relancer l'entraînement.
"""

from __future__ import annotations

import json
import logging
import threading
from collections import OrderedDict
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from epiveille_ml.core.errors import NotFoundError

if TYPE_CHECKING:
    import pandas as pd

logger = logging.getLogger(__name__)

MAX_MODELS = 20
LOCAL_PREFIX = "local-"


@dataclass
class TrainedModel:
    """Un modèle entraîné et les données qu'il a vues (après la recette)."""

    model_id: str
    family: str
    algorithm: str
    dataset: str
    target: str
    model: Any
    X_train: pd.DataFrame
    X_test: pd.DataFrame
    y_test: pd.Series
    recipe: dict[str, Any] | None = None
    labels: list[str] = field(default_factory=list)


_models: OrderedDict[str, TrainedModel] = OrderedDict()
_lock = threading.Lock()


def remember(trained: TrainedModel) -> None:
    """Garde le modèle ; au-delà de MAX_MODELS, le plus ancien est oublié."""
    with _lock:
        _models[trained.model_id] = trained
        _models.move_to_end(trained.model_id)
        while len(_models) > MAX_MODELS:
            _models.popitem(last=False)


def get(model_id: str) -> TrainedModel:
    """Le modèle demandé : en mémoire, sinon rechargé depuis MLflow."""
    with _lock:
        trained = _models.get(model_id)
    if trained is not None:
        return trained
    if model_id.startswith(LOCAL_PREFIX):
        raise NotFoundError(
            f"Modèle {model_id} introuvable : il n'a pas été enregistré dans MLflow et le "
            "service a redémarré. Relancez l'entraînement."
        )
    trained = _reload_from_mlflow(model_id)
    remember(trained)
    return trained


def forget_all() -> None:
    """Vide la mémoire (tests)."""
    with _lock:
        _models.clear()


def _reload_from_mlflow(run_id: str) -> TrainedModel:
    """Recharge le modèle du run et refait ses données à l'identique."""
    from epiveille_ml.core.config import get_settings
    from epiveille_ml.lifecycle.tracking import _reachable
    from epiveille_ml.ml.supervised.train import prepare_data

    uri = get_settings().mlflow_tracking_uri
    if not _reachable(uri):
        raise NotFoundError(f"Modèle {run_id} introuvable : MLflow ne répond pas.")

    import mlflow
    import mlflow.sklearn
    from mlflow.exceptions import MlflowException

    try:
        run = mlflow.MlflowClient(tracking_uri=uri).get_run(run_id)
    except MlflowException as error:
        raise NotFoundError(f"Modèle {run_id} introuvable dans MLflow.") from error
    tags, params = run.data.tags, run.data.params
    if tags.get("origin") != "atelier":
        raise NotFoundError(f"Le run {run_id} n'est pas un entraînement de l'atelier.")

    recipe = json.loads(tags["recipe"]) if tags.get("recipe") else None
    data = prepare_data(
        family=tags["family"],
        dataset=tags["dataset"],
        target=tags["target"],
        recipe=recipe,
        test_size=float(params.get("test_size", 0.25)),
        seed=int(params.get("seed", 42)),
    )
    mlflow.set_tracking_uri(uri)
    model = mlflow.sklearn.load_model(f"runs:/{run_id}/model")
    logger.info("Modèle %s rechargé depuis MLflow.", run_id)
    return TrainedModel(
        model_id=run_id,
        family=tags["family"],
        algorithm=tags["algorithm"],
        dataset=tags["dataset"],
        target=tags["target"],
        model=model,
        X_train=data.X_train,
        X_test=data.X_test,
        y_test=data.y_test,
        recipe=recipe,
        labels=[str(label) for label in getattr(model, "classes_", [])],
    )
