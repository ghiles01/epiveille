"""Algorithmes de classification. (Lot 2)"""

from __future__ import annotations

from typing import Any

from epiveille_ml.core.errors import NotImplementedYet
from epiveille_ml.core.registry import Param, register


@register(
    "classification",
    "decision_tree",
    "Arbre de décision",
    description="Très lisible, sert de point de comparaison.",
    params=(
        Param("max_depth", "int", 5, "Profondeur maximale", min=1, max=50),
        Param("random_state", "int", 42, "Graine aléatoire"),
    ),
)
def decision_tree(**params: Any) -> Any:
    raise NotImplementedYet("Arbre de décision", "lot 2")


@register(
    "classification",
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
def random_forest(**params: Any) -> Any:
    """EXEMPLE DE RÉFÉRENCE : copiez ce modèle pour coder les autres algorithmes.

    1. La fonction reçoit les réglages déjà convertis et vérifiés par le registre.
    2. Elle renvoie un objet scikit-learn non entraîné (fit/predict).
    3. On passe implemented=True dans @register quand elle est codée et testée.
    """
    # Import dans la fonction : le service démarre plus vite.
    from sklearn.ensemble import RandomForestClassifier

    return RandomForestClassifier(n_jobs=-1, **params)


@register(
    "classification",
    "gradient_boosting",
    "Gradient boosting",
    description="Souvent le plus précis sur des tableaux.",
    params=(
        Param("n_estimators", "int", 300, "Nombre d'arbres", min=10, max=5000),
        Param("learning_rate", "float", 0.05, "Taux d'apprentissage", min=0.001, max=1.0),
        Param("random_state", "int", 42, "Graine aléatoire"),
    ),
)
def gradient_boosting(**params: Any) -> Any:
    raise NotImplementedYet("Gradient boosting", "lot 2")


@register(
    "classification",
    "svm",
    "SVM",
    description="Efficace sur de petits jeux de données (mise à l'échelle incluse).",
    params=(
        Param("C", "float", 1.0, "Régularisation (C)", min=0.001),
        Param("kernel", "choice", "rbf", "Noyau", choices=("rbf", "linear", "poly")),
    ),
)
def svm(**params: Any) -> Any:
    raise NotImplementedYet("SVM", "lot 2")


@register(
    "classification",
    "knn",
    "K plus proches voisins",
    description="Se fonde sur la ressemblance entre observations.",
    params=(Param("n_neighbors", "int", 5, "Nombre de voisins", min=1, max=200),),
)
def knn(**params: Any) -> Any:
    raise NotImplementedYet("K plus proches voisins", "lot 2")


@register(
    "classification",
    "logistic_regression",
    "Régression logistique",
    description="Référence simple et interprétable.",
    params=(Param("C", "float", 1.0, "Régularisation (C)", min=0.001),),
)
def logistic_regression(**params: Any) -> Any:
    raise NotImplementedYet("Régression logistique", "lot 2")


@register(
    "classification",
    "naive_bayes",
    "Bayes naïf",
    description="Très rapide.",
)
def naive_bayes(**params: Any) -> Any:
    raise NotImplementedYet("Bayes naïf", "lot 2")
