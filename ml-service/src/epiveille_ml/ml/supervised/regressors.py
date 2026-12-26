"""Algorithmes de régression. (Lot 2, codés en T7)"""

from __future__ import annotations

from typing import Any

from epiveille_ml.core.registry import Param, register


@register(
    "regression",
    "linear",
    "Régression linéaire",
    description="Référence simple et interprétable.",
    implemented=True,
)
def linear(**params: Any) -> Any:
    from sklearn.linear_model import LinearRegression

    return LinearRegression(**params)


@register(
    "regression",
    "ridge",
    "Ridge",
    description="Régression linéaire régularisée (L2).",
    params=(Param("alpha", "float", 1.0, "Régularisation", min=0.0),),
    implemented=True,
)
def ridge(**params: Any) -> Any:
    from sklearn.linear_model import Ridge
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    # La pénalité dépend de l'échelle des variables : on les met à la même échelle.
    return make_pipeline(StandardScaler(), Ridge(**params))


@register(
    "regression",
    "lasso",
    "Lasso",
    description="Régression linéaire régularisée (L1), sélectionne des variables.",
    params=(Param("alpha", "float", 1.0, "Régularisation", min=0.0),),
    implemented=True,
)
def lasso(**params: Any) -> Any:
    from sklearn.linear_model import Lasso
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    # La pénalité dépend de l'échelle des variables : on les met à la même échelle.
    return make_pipeline(StandardScaler(), Lasso(**params))


@register(
    "regression",
    "random_forest",
    "Forêt aléatoire",
    description="Robuste, demande peu de réglages.",
    params=(
        Param("n_estimators", "int", 200, "Nombre d'arbres", min=10, max=2000),
        Param(
            "max_depth",
            "int",
            None,
            "Profondeur maximale",
            min=1,
            max=100,
            help="Vide = sans limite",
        ),
        Param("random_state", "int", 42, "Graine aléatoire"),
    ),
    implemented=True,
)
def random_forest_regressor(**params: Any) -> Any:
    """Même modèle que random_forest dans classifiers.py."""
    from sklearn.ensemble import RandomForestRegressor

    return RandomForestRegressor(n_jobs=-1, **params)


@register(
    "regression",
    "gradient_boosting",
    "Gradient boosting",
    description="Souvent le plus précis sur des tableaux.",
    params=(
        Param("n_estimators", "int", 300, "Nombre d'arbres", min=10, max=5000),
        Param("learning_rate", "float", 0.05, "Taux d'apprentissage", min=0.001, max=1.0),
        Param("random_state", "int", 42, "Graine aléatoire"),
    ),
    implemented=True,
)
def gradient_boosting_regressor(**params: Any) -> Any:
    from sklearn.ensemble import GradientBoostingRegressor

    return GradientBoostingRegressor(**params)


@register(
    "regression",
    "svr",
    "SVR",
    description="SVM pour la régression (mise à l'échelle incluse).",
    params=(Param("C", "float", 1.0, "Régularisation (C)", min=0.001),),
    implemented=True,
)
def svr(**params: Any) -> Any:
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.svm import SVR

    return make_pipeline(StandardScaler(), SVR(**params))


@register(
    "regression",
    "knn",
    "K plus proches voisins",
    description="Moyenne des voisins les plus proches.",
    params=(Param("n_neighbors", "int", 5, "Nombre de voisins", min=1, max=200),),
    implemented=True,
)
def knn_regressor(**params: Any) -> Any:
    from epiveille_ml.ml.supervised.classifiers import _knn

    return _knn("KNeighborsRegressor", params)
