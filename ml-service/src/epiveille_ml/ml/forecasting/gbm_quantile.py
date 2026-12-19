"""Modèle principal : gradient boosting par quantiles (LightGBM). (T2)

Un modèle par horizon et par quantile : le q50 donne la prévision, q10 et q90 l'intervalle
à 80 %. Les variables sont celles de la table de prévision (valeurs actuelles et passées,
tendance, régions voisines, calendrier), plus la région et la classe d'âge.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from epiveille_ml.core.errors import DataValidationError
from epiveille_ml.core.registry import Param, register
from epiveille_ml.data.epidemic.forecast_table import HORIZONS, TARGET
from epiveille_ml.ml.forecasting.base import TableForecaster, parse_quantiles

if TYPE_CHECKING:
    import pandas as pd

CATEGORIES = ["region_code", "age_group"]
NOT_FEATURES = {"week", "season", *(f"target_h{horizon}" for horizon in HORIZONS)}


class LightGBMQuantile(TableForecaster):
    def __init__(
        self,
        quantiles: tuple[float, ...] = (0.1, 0.5, 0.9),
        n_estimators: int = 500,
        learning_rate: float = 0.05,
        random_state: int = 0,
    ) -> None:
        self.fitted_quantiles = tuple(sorted(quantiles))
        self.n_estimators = n_estimators
        self.learning_rate = learning_rate
        self.random_state = random_state

    def _features(self, rows: pd.DataFrame) -> pd.DataFrame:
        import pandas as pd

        features = rows[[c for c in rows.columns if c not in NOT_FEATURES]].copy()
        for column in CATEGORIES:
            features[column] = pd.Categorical(features[column], categories=self.categories_[column])
        for column in features.columns:
            if features[column].dtype == bool:
                features[column] = features[column].astype(int)
        return features[self.feature_names_]

    def _fit_table(self, table: pd.DataFrame, history: pd.DataFrame) -> None:
        from lightgbm import LGBMRegressor

        self.categories_ = {column: sorted(table[column].unique()) for column in CATEGORIES}
        self.feature_names_ = [c for c in table.columns if c not in NOT_FEATURES]
        self.models_ = {}
        for horizon in HORIZONS:
            known = table[table[f"target_h{horizon}"].notna() & table[TARGET].notna()]
            if len(known) < 20:
                raise DataValidationError("Pas assez d'historique pour entraîner LightGBM.")
            X = self._features(known)
            y = known[f"target_h{horizon}"]
            for quantile in self.fitted_quantiles:
                model = LGBMRegressor(
                    objective="quantile",
                    alpha=quantile,
                    n_estimators=self.n_estimators,
                    learning_rate=self.learning_rate,
                    min_child_samples=10,
                    random_state=self.random_state,
                    verbose=-1,
                )
                self.models_[(horizon, quantile)] = model.fit(X, y)

    def _quantiles(self, rows, observations, horizon: int, quantiles):
        import numpy as np

        X = self._features(rows)
        return np.column_stack(
            [self.models_[(horizon, quantile)].predict(X) for quantile in quantiles]
        )


@register(
    "forecasting",
    "lightgbm_quantile",
    "LightGBM par quantiles",
    description="Prévision à 1 et 2 semaines, avec intervalle.",
    params=(
        Param("quantiles", "str", "0.1,0.5,0.9", "Quantiles"),
        Param("n_estimators", "int", 500, "Nombre d'arbres", min=50, max=5000),
        Param("learning_rate", "float", 0.05, "Taux d'apprentissage", min=0.001, max=1.0),
    ),
    implemented=True,
)
def lightgbm_quantile(
    quantiles: str = "0.1,0.5,0.9",
    n_estimators: int = 500,
    learning_rate: float = 0.05,
    **params: Any,
) -> LightGBMQuantile:
    return LightGBMQuantile(
        quantiles=parse_quantiles(quantiles),
        n_estimators=n_estimators,
        learning_rate=learning_rate,
    )
