"""Suivi des expériences dans MLflow. (Lot 3)

log_run est codé : l'exemple de l'étape 7 (ml/supervised/train.py) l'utilise.
Le lot 3 s'appuie dessus pour les modèles enregistrés, la promotion et la comparaison.
Interface de MLflow : http://localhost:5000 (ou le port MLFLOW_PORT du fichier .env).
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import TYPE_CHECKING, Any

import httpx

from epiveille_ml.core.config import get_settings

if TYPE_CHECKING:
    import pandas as pd

logger = logging.getLogger(__name__)

# Types internes de scikit-learn que le format skops accepte de recharger. Nos modèles sont
# fabriqués par la plateforme, donc fiables. Si un nouvel algorithme fait échouer
# l'enregistrement (« untrusted types » dans les logs), ajoutez ici le type cité, après
# avoir vérifié qu'il vient bien de scikit-learn.
TRUSTED_SKOPS_TYPES = [
    "sklearn.tree._tree.Tree",  # arbres, forêts, gradient boosting
    "sklearn.calibration._CalibratedClassifier",  # SVM (probabilités calibrées)
    "sklearn.calibration._SigmoidCalibration",
]


def log_run(
    experiment: str,
    params: dict[str, Any],
    metrics: dict[str, float],
    tags: dict[str, str] | None = None,
    model: Any = None,
    sample: pd.DataFrame | None = None,
    artifacts: list[Path] | None = None,
) -> str | None:
    """Enregistre un entraînement ou une analyse. Renvoie l'identifiant du run MLflow.

    model : modèle scikit-learn entraîné, sauvegardé dans le run (dossier "model").
    sample : quelques lignes d'entrée, pour décrire les colonnes attendues par le modèle.
    artifacts : fichiers joints au run tels quels (par exemple un modèle PyTorch, T18).
    Tags conseillés : dataset, target, recipe (JSON), as_of.

    Renvoie None si MLflow ne répond pas : le calcul n'est pas perdu pour l'utilisateur,
    mais il n'est pas tracé. Le message d'erreur est dans les logs de ml-service.
    """
    uri = get_settings().mlflow_tracking_uri
    if not _reachable(uri):
        logger.warning("MLflow injoignable (%s) : run non enregistré.", uri)
        return None

    # Import tardif : MLflow est long à charger.
    import mlflow
    import mlflow.sklearn

    try:
        mlflow.set_tracking_uri(uri)
        with mlflow.start_run(experiment_id=_experiment_id(experiment, uri)) as run:
            mlflow.log_params(params)
            mlflow.log_metrics(metrics)
            mlflow.set_tags(tags or {})
            for artifact in artifacts or []:
                mlflow.log_artifact(str(artifact))
            if model is not None:
                signature = None
                if sample is not None:
                    signature = mlflow.models.infer_signature(sample, model.predict(sample))
                mlflow.sklearn.log_model(
                    model,
                    name="model",
                    signature=signature,
                    # Format skops : le rechargement n'exécute pas de code, contrairement à pickle.
                    serialization_format=mlflow.sklearn.SERIALIZATION_FORMAT_SKOPS,
                    skops_trusted_types=TRUSTED_SKOPS_TYPES,
                    # Liste fixe : évite l'analyse automatique des imports, très lente.
                    pip_requirements=mlflow.sklearn.get_default_pip_requirements(
                        include_skops=True
                    ),
                )
        return run.info.run_id
    except Exception:
        # Volontairement large : une panne du suivi ne doit pas faire échouer le calcul.
        logger.exception("Échec de l'enregistrement dans MLflow.")
        return None


def _experiment_id(name: str, uri: str) -> str:
    """L'identifiant de l'expérience, créée si besoin.

    On passe l'identifiant à start_run au lieu d'appeler mlflow.set_experiment : ce dernier
    modifie un réglage global, partagé par les requêtes traitées en même temps.
    """
    from mlflow import MlflowClient
    from mlflow.exceptions import MlflowException

    client = MlflowClient(tracking_uri=uri)
    existing = client.get_experiment_by_name(name)
    if existing is not None:
        return existing.experiment_id
    try:
        return client.create_experiment(name)
    except MlflowException:
        # Créée entre-temps par une autre requête.
        return client.get_experiment_by_name(name).experiment_id


def _reachable(uri: str) -> bool:
    """Vérifie rapidement que le serveur répond, pour ne pas attendre ses délais d'attente."""
    if not uri.startswith(("http://", "https://")):
        return True
    try:
        return httpx.get(f"{uri.rstrip('/')}/health", timeout=3).is_success
    except httpx.HTTPError:
        return False
