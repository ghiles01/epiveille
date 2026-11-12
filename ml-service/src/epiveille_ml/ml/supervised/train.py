"""Entraînement supervisé de bout en bout : l'exemple complet de l'étape 7.

    jeu de données -> séparation -> algorithme du registre -> mesures -> MLflow

La fonction est générique : tout algorithme de classification ou de régression marqué
implemented=True dans le registre fonctionne ici sans rien changer.

Elle est synchrone (la requête attend la fin du calcul), ce qui suffit pour de petits jeux.
Pour les gros jeux et le mode automatique, le lot 2 la fera tourner dans le flow Prefect
« analysis-job » (flows/analysis_job.py), sans la modifier.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Literal

from epiveille_ml.core import registry
from epiveille_ml.core.errors import DataValidationError
from epiveille_ml.data.loader import load_dataset
from epiveille_ml.lifecycle.tracking import log_run
from epiveille_ml.ml.supervised.evaluation import (
    Evaluation,
    classification_metrics,
    regression_metrics,
)
from epiveille_ml.preprocessing.splitting import split

if TYPE_CHECKING:
    import pandas as pd

Task = Literal["classification", "regression"]

MAX_CLASSES = 50
TOP_FEATURES = 10


@dataclass
class TrainingOutcome:
    family: Task
    algorithm: str
    dataset: str
    target: str
    train_rows: int
    test_rows: int
    evaluation: Evaluation
    experiment: str
    run_id: str | None
    duration_seconds: float
    # (colonne, importance), de la plus importante à la moins importante.
    feature_importances: list[tuple[str, float]] = field(default_factory=list)


def train(
    family: Task,
    algorithm: str,
    dataset: str,
    target: str,
    params: dict[str, Any] | None = None,
    test_size: float = 0.25,
    seed: int = 42,
    requested_by: str | None = None,
) -> TrainingOutcome:
    """Entraîne, mesure sur la partie test et enregistre le run dans MLflow."""
    started = time.perf_counter()
    if family not in ("classification", "regression"):
        raise DataValidationError(f"Famille non supervisée : {family}")

    # 1. L'algorithme d'abord : s'il n'est pas codé (501) ou mal réglé (422), on s'arrête
    #    avant de charger les données.
    values = registry.resolve_params(family, algorithm, params or {})
    model = registry.create(family, algorithm, **values)

    # 2. Les données.
    df = load_dataset(dataset)
    if target not in df.columns:
        raise DataValidationError(f"Colonne cible introuvable : {target}")
    _check_features(df.drop(columns=[target]))
    _check_target(df[target], family)

    # 3. Séparation, entraînement, prédiction sur la partie test.
    method = "stratified" if family == "classification" else "random"
    train_df, test_df = split(df, target, method=method, test_size=test_size, seed=seed)
    X_train, y_train = train_df.drop(columns=[target]), train_df[target]
    X_test, y_test = test_df.drop(columns=[target]), test_df[target]

    model.fit(X_train, y_train)
    y_pred = model.predict(X_test)

    # 4. Mesures.
    if family == "classification":
        scores = model.predict_proba(X_test) if hasattr(model, "predict_proba") else None
        evaluation = classification_metrics(y_test, y_pred, scores, labels=list(model.classes_))
    else:
        evaluation = regression_metrics(y_test, y_pred)

    # 5. Suivi MLflow : réglages, mesures, contexte et modèle.
    experiment = f"atelier-{family}"
    run_id = log_run(
        experiment,
        params={**values, "test_size": test_size, "split": method, "seed": seed},
        metrics=evaluation.metrics,
        tags={
            "family": family,
            "algorithm": algorithm,
            "dataset": dataset,
            "target": target,
            "requested_by": requested_by or "inconnu",
            "origin": "atelier",
        },
        model=model,
        sample=X_train.head(5),
    )

    return TrainingOutcome(
        family=family,
        algorithm=algorithm,
        dataset=dataset,
        target=target,
        train_rows=len(train_df),
        test_rows=len(test_df),
        evaluation=evaluation,
        experiment=experiment,
        run_id=run_id,
        duration_seconds=round(time.perf_counter() - started, 3),
        feature_importances=_feature_importances(model, list(X_train.columns)),
    )


def _check_features(X: pd.DataFrame) -> None:
    """Sans prétraitement, les algorithmes attendent des colonnes numériques et complètes."""
    import pandas as pd

    text_columns = [col for col in X.columns if not pd.api.types.is_numeric_dtype(X[col])]
    if text_columns:
        raise DataValidationError(
            "Colonnes non numériques : "
            + ", ".join(map(str, text_columns[:5]))
            + ". Il faut d'abord les encoder (prétraitement, lot 2)."
        )
    missing = [col for col in X.columns if X[col].isna().any()]
    if missing:
        raise DataValidationError(
            "Valeurs manquantes dans : "
            + ", ".join(map(str, missing[:5]))
            + ". Il faut d'abord les compléter (prétraitement, lot 2)."
        )


def _check_target(y: pd.Series, family: Task) -> None:
    import pandas as pd

    if y.isna().any():
        raise DataValidationError("La colonne cible contient des valeurs manquantes.")
    if family == "regression":
        if not pd.api.types.is_numeric_dtype(y) or pd.api.types.is_bool_dtype(y):
            raise DataValidationError("En régression, la cible doit être numérique.")
        return
    counts = y.value_counts()
    if len(counts) < 2:
        raise DataValidationError("La cible ne contient qu'une seule classe.")
    if len(counts) > MAX_CLASSES:
        raise DataValidationError(
            f"La cible a {len(counts)} valeurs différentes : c'est sans doute une régression."
        )
    if counts.min() < 2:
        raise DataValidationError(
            f"La classe « {counts.idxmin()} » n'a qu'une observation : impossible de la "
            "répartir entre entraînement et test."
        )


def _feature_importances(model: Any, columns: list[str]) -> list[tuple[str, float]]:
    """Importances fournies par le modèle lui-même (arbres et forêts).

    Pour les autres modèles, la liste est vide : l'importance par permutation, valable
    pour tous, sera dans explain/importance.py (lot 2).
    """
    importances = getattr(model, "feature_importances_", None)
    if importances is None:
        return []
    pairs = list(zip(columns, map(float, importances), strict=True))
    pairs.sort(key=lambda pair: pair[1], reverse=True)
    return pairs[:TOP_FEATURES]
