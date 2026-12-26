"""Importance des variables. (Lot 2, codé en T7)

builtin : l'importance calculée par le modèle lui-même (arbres et forêts seulement).
permutation : la baisse du score quand on mélange une variable dans la partie test.
Valable pour tous les modèles, mais demande la vraie cible.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from epiveille_ml.core.errors import DataValidationError
from epiveille_ml.core.registry import Param, register
from epiveille_ml.explain._common import unwrap

if TYPE_CHECKING:
    import pandas as pd


class _Importance:
    def __init__(self, method: str) -> None:
        self.method = method

    def explain(self, model: Any, X: pd.DataFrame, y: pd.Series | None = None) -> dict[str, Any]:
        if self.method == "builtin":
            values = getattr(unwrap(model), "feature_importances_", None)
            if values is None:
                raise DataValidationError(
                    "Ce modèle ne fournit pas d'importances : choisissez « permutation »."
                )
        else:
            if y is None:
                raise DataValidationError("La méthode « permutation » a besoin de la cible.")
            from sklearn.inspection import permutation_importance

            values = permutation_importance(
                model, X, y, n_repeats=5, random_state=0, n_jobs=1
            ).importances_mean

        pairs = sorted(
            zip(X.columns, map(float, values), strict=True), key=lambda p: p[1], reverse=True
        )
        return {
            "method": self.method,
            "importances": [{"feature": str(name), "importance": value} for name, value in pairs],
        }


@register(
    "explain",
    "importance",
    "Importance des variables",
    description="Quelles variables comptent le plus pour le modèle.",
    params=(
        Param("method", "choice", "permutation", "Méthode", choices=("builtin", "permutation")),
    ),
    implemented=True,
)
def importance(**params: Any) -> Any:
    return _Importance(**params)
