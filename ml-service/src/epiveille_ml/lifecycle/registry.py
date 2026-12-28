"""Registre des modèles (MLflow Model Registry). (Lot 3)"""

from __future__ import annotations

import logging
from typing import Any

from mlflow import MlflowClient
from mlflow.exceptions import MlflowException
from mlflow.protos.databricks_pb2 import ErrorCode

from epiveille_ml.core.config import get_settings

CHAMPION = "champion"
CHALLENGER = "challenger"

logger = logging.getLogger(__name__)


def register_model(run_id: str, name: str) -> int | None:
    """Crée une version depuis un run et la marque comme challenger.

    Une indisponibilité du registre ne doit pas annuler l'entraînement déjà effectué.
    """
    uri = get_settings().mlflow_tracking_uri
    try:
        client = MlflowClient(tracking_uri=uri)
        model_version = client.create_model_version(
            name=name,
            source=f"runs:/{run_id}/model",
            run_id=run_id,
        )
        version = int(model_version.version)
        client.set_registered_model_alias(name, CHALLENGER, str(version))
        return version
    except Exception:
        logger.exception("Impossible d'enregistrer le modèle %s dans MLflow.", name)
        return None


def get_champion(name: str) -> dict[str, Any] | None:
    """Renvoie les détails de la version portant l'alias champion, ou None."""
    client = MlflowClient(tracking_uri=get_settings().mlflow_tracking_uri)
    try:
        registered_model = client.get_registered_model(name)
    except MlflowException as error:
        if is_missing_resource(error):
            return None
        raise

    if CHAMPION not in registered_model.aliases:
        return None
    version = client.get_model_version_by_alias(name, CHAMPION)
    return version.to_dictionary()


def set_alias(name: str, version: int, alias: str) -> None:
    """Pose ou remplace un alias sur une version du modèle."""
    client = MlflowClient(tracking_uri=get_settings().mlflow_tracking_uri)
    client.set_registered_model_alias(name, alias, str(version))


def is_missing_resource(error: MlflowException) -> bool:
    missing_code = ErrorCode.Name(ErrorCode.RESOURCE_DOES_NOT_EXIST)
    status_getter = getattr(error, "get_http_status_code", None)
    return (
        str(error.error_code) == missing_code
        or error.error_code == ErrorCode.RESOURCE_DOES_NOT_EXIST
        or (status_getter is not None and status_getter() == 404)
    )
