"""Modèles enregistrés, champion et challenger. (Lot 3)"""

from typing import Any

from fastapi import APIRouter, HTTPException
from mlflow import MlflowClient
from mlflow.exceptions import MlflowException

from epiveille_ml.core.config import get_settings
from epiveille_ml.lifecycle.registry import (
    CHALLENGER,
    CHAMPION,
    is_missing_resource,
    set_alias,
)

router = APIRouter(prefix="/models", tags=["modèles"])


@router.get("")
def list_models() -> list[dict[str, Any]]:
    """Liste les modèles enregistrés et les versions champion/challenger."""
    client = MlflowClient(tracking_uri=get_settings().mlflow_tracking_uri)
    try:
        registered_models = client.search_registered_models()
        return [_model_summary(client, model) for model in registered_models]
    except MlflowException as error:
        raise HTTPException(status_code=503, detail=f"MLflow indisponible : {error}") from error


@router.post("/{name}/promote")
def promote(name: str, version: int) -> dict[str, Any]:
    """Vérifie une version, la promeut en champion et renvoie ses détails."""
    client = MlflowClient(tracking_uri=get_settings().mlflow_tracking_uri)
    try:
        model_version = client.get_model_version(name, str(version))
    except MlflowException as error:
        if is_missing_resource(error):
            raise HTTPException(
                status_code=404, detail=f"Modèle ou version inconnue : {name} v{version}"
            ) from error
        raise HTTPException(status_code=503, detail=f"MLflow indisponible : {error}") from error

    try:
        set_alias(name, version, CHAMPION)
        registered_model = client.get_registered_model(name)
        aliases = dict(registered_model.aliases)
        run = client.get_run(model_version.run_id)
    except MlflowException as error:
        raise HTTPException(status_code=503, detail=f"MLflow indisponible : {error}") from error

    return {
        "name": model_version.name,
        "version": int(model_version.version),
        "runId": model_version.run_id,
        "source": model_version.source,
        "status": model_version.status,
        "aliases": aliases,
        "metrics": dict(run.data.metrics),
        "tags": dict(run.data.tags),
    }


def _model_summary(client: MlflowClient, registered_model: Any) -> dict[str, Any]:
    versions = {
        alias: _version_summary(client, registered_model.name, version)
        for alias, version in registered_model.aliases.items()
        if alias in (CHAMPION, CHALLENGER)
    }
    candidate = versions.get(CHALLENGER) or versions.get(CHAMPION) or {}
    family = candidate.get("tags", {}).get("family", "unknown")
    metric = "accuracy" if family == "classification" else "mae" if family == "regression" else ""
    all_metrics = candidate.get("metrics", {})
    if metric not in all_metrics:
        metric = next(iter(all_metrics), "")

    champion = versions.get(CHAMPION)
    challenger = versions.get(CHALLENGER)
    return {
        "name": registered_model.name,
        "kind": family,
        "championVersion": champion["version"] if champion else None,
        "challengerVersion": challenger["version"] if challenger else None,
        "metric": metric,
        "championScore": champion.get("metrics", {}).get(metric) if champion else None,
        "challengerScore": challenger.get("metrics", {}).get(metric) if challenger else None,
    }


def _version_summary(client: MlflowClient, name: str, version: str) -> dict[str, Any]:
    model_version = client.get_model_version(name, str(version))
    run = client.get_run(model_version.run_id)
    return {
        "version": int(model_version.version),
        "metrics": dict(run.data.metrics),
        "tags": dict(run.data.tags),
    }
