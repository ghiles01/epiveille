"""Évaluation par validation croisée. (Lot 2)"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from epiveille_ml.core.errors import NotImplementedYet

if TYPE_CHECKING:
    import pandas as pd


CLASSIFICATION_METRICS = ("accuracy", "precision", "recall", "f1", "roc_auc")
REGRESSION_METRICS = ("mae", "rmse", "r2")


def evaluate(
    model: Any,
    X: pd.DataFrame,
    y: pd.Series,
    task: str,
    cv: int = 5,
    temporal: bool = False,
) -> dict[str, Any]:
    """Mesures moyennes et données des graphiques (matrice de confusion, ROC, résidus).

    temporal=True : découpage qui respecte l'ordre du temps.
    """
    raise NotImplementedYet("Évaluation d'un modèle", "lot 2")
