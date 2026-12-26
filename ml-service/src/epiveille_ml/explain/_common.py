"""Petits outils partagés par les méthodes d'explication. (T7)"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    import numpy as np
    import pandas as pd

TOP_CONTRIBUTIONS = 10


def unwrap(model: Any) -> Any:
    """Le dernier maillon d'un pipeline scikit-learn (l'estimateur lui-même)."""
    steps = getattr(model, "steps", None)
    return steps[-1][1] if steps else model


def is_tree_model(model: Any) -> bool:
    """Arbre, forêt ou gradient boosting de scikit-learn, sans pipeline autour."""
    from sklearn.ensemble import BaseEnsemble
    from sklearn.tree import BaseDecisionTree

    return getattr(model, "steps", None) is None and isinstance(
        model, BaseDecisionTree | BaseEnsemble
    )


def plain(value: Any) -> Any:
    """Convertit en valeurs Python transformables en JSON (numpy -> int, float, str)."""
    import math

    import numpy as np

    if isinstance(value, np.generic):
        value = value.item()
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, int | str | bool) or value is None:
        return value
    return str(value)


def row_values(X: pd.DataFrame, position: int) -> dict[str, Any]:
    return {str(col): plain(X.iloc[position][col]) for col in X.columns}


def ranked(features: list[str], values: np.ndarray, key: str) -> list[dict[str, Any]]:
    """[{feature, key: valeur}], de la plus forte (en valeur absolue) à la plus faible."""
    pairs = sorted(zip(features, values, strict=True), key=lambda p: abs(p[1]), reverse=True)
    return [{"feature": str(name), key: float(value)} for name, value in pairs]
