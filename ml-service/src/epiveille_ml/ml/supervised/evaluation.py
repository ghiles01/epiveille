"""Mesures de qualité des modèles supervisés. (Lot 2)

classification_metrics et regression_metrics sont codés (exemple de l'étape 7).
Reste à coder : evaluate, la validation croisée.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from epiveille_ml.core.errors import NotImplementedYet

if TYPE_CHECKING:
    import pandas as pd


CLASSIFICATION_METRICS = ("accuracy", "precision", "recall", "f1", "roc_auc")
REGRESSION_METRICS = ("mae", "rmse", "r2")


@dataclass
class Evaluation:
    """Les mesures, et pour la classification, la matrice de confusion.

    confusion_matrix[i][j] : nombre d'observations de classe labels[i] prédites labels[j].
    """

    metrics: dict[str, float]
    labels: list[str] = field(default_factory=list)
    confusion_matrix: list[list[int]] = field(default_factory=list)


def classification_metrics(
    y_true: Sequence[Any],
    y_pred: Sequence[Any],
    y_score: Any = None,
    labels: Sequence[Any] | None = None,
) -> Evaluation:
    """Exactitude, précision, rappel, F1 (moyennes par classe) et AUC ROC si deux classes.

    y_score : probabilités de predict_proba, colonnes dans l'ordre de labels.
    """
    import numpy as np
    from sklearn import metrics as m

    labels = list(labels) if labels is not None else sorted(set(y_true) | set(y_pred))
    values = {
        "accuracy": m.accuracy_score(y_true, y_pred),
        "precision": m.precision_score(
            y_true, y_pred, labels=labels, average="macro", zero_division=0
        ),
        "recall": m.recall_score(y_true, y_pred, labels=labels, average="macro", zero_division=0),
        "f1": m.f1_score(y_true, y_pred, labels=labels, average="macro", zero_division=0),
    }
    if y_score is not None and len(labels) == 2:
        is_positive = np.asarray(y_true) == labels[1]
        if 0 < is_positive.sum() < len(is_positive):
            values["roc_auc"] = m.roc_auc_score(is_positive, np.asarray(y_score)[:, 1])
    matrix = m.confusion_matrix(y_true, y_pred, labels=labels)
    return Evaluation(
        metrics=_finite(values),
        labels=[str(label) for label in labels],
        confusion_matrix=matrix.tolist(),
    )


def regression_metrics(y_true: Sequence[float], y_pred: Sequence[float]) -> Evaluation:
    """Erreur absolue moyenne, racine de l'erreur quadratique moyenne et R²."""
    from sklearn import metrics as m

    values = {
        "mae": m.mean_absolute_error(y_true, y_pred),
        "rmse": m.root_mean_squared_error(y_true, y_pred),
        "r2": m.r2_score(y_true, y_pred),
    }
    return Evaluation(metrics=_finite(values))


def evaluate(
    model: Any,
    X: pd.DataFrame,
    y: pd.Series,
    task: str,
    cv: int = 5,
    temporal: bool = False,
) -> dict[str, Any]:
    """Validation croisée : mesures moyennes et écarts-types sur cv découpages.

    temporal=True : découpage qui respecte l'ordre du temps.
    """
    raise NotImplementedYet("Validation croisée", "lot 2")


def _finite(values: dict[str, Any]) -> dict[str, float]:
    """Convertit en float Python et retire les valeurs impossibles à écrire en JSON."""
    converted = {name: float(value) for name, value in values.items()}
    return {name: value for name, value in converted.items() if math.isfinite(value)}
