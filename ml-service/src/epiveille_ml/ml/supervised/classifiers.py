"""Algorithmes de classification. (Lot 2, codés en T7)

Chaque fonction renvoie un modèle scikit-learn non entraîné. Les modèles sensibles à
l'échelle des variables (SVM, voisins, logistique) sont précédés d'une mise à l'échelle :
l'utilisateur n'a pas à y penser dans sa recette.
"""

from __future__ import annotations

from typing import Any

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
    implemented=True,
)
def decision_tree(**params: Any) -> Any:
    from sklearn.tree import DecisionTreeClassifier

    return DecisionTreeClassifier(**params)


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
    implemented=True,
)
def gradient_boosting(**params: Any) -> Any:
    from sklearn.ensemble import GradientBoostingClassifier

    return GradientBoostingClassifier(**params)


@register(
    "classification",
    "svm",
    "SVM",
    description="Efficace sur de petits jeux de données (mise à l'échelle incluse).",
    params=(
        Param("C", "float", 1.0, "Régularisation (C)", min=0.001),
        Param("kernel", "choice", "rbf", "Noyau", choices=("rbf", "linear", "poly")),
    ),
    implemented=True,
)
def svm(**params: Any) -> Any:
    """Les probabilités (AUC, SHAP) viennent d'une calibration sur l'entraînement."""
    from sklearn.calibration import CalibratedClassifierCV
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.svm import SVC

    return make_pipeline(StandardScaler(), CalibratedClassifierCV(SVC(**params), ensemble=False))


@register(
    "classification",
    "knn",
    "K plus proches voisins",
    description="Se fonde sur la ressemblance entre observations.",
    params=(Param("n_neighbors", "int", 5, "Nombre de voisins", min=1, max=200),),
    implemented=True,
)
def knn(**params: Any) -> Any:
    return _knn("KNeighborsClassifier", params)


@register(
    "classification",
    "logistic_regression",
    "Régression logistique",
    description="Référence simple et interprétable.",
    params=(Param("C", "float", 1.0, "Régularisation (C)", min=0.001),),
    implemented=True,
)
def logistic_regression(**params: Any) -> Any:
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    # scikit-learn 1.10 remplace C par alpha = 1 / C (mêmes résultats) ; C reste pour les
    # versions plus anciennes. L'interface garde C, plus connu.
    if "alpha" in LogisticRegression().get_params():
        model = LogisticRegression(max_iter=1000, alpha=1 / params["C"])
    else:
        model = LogisticRegression(max_iter=1000, C=params["C"])
    return make_pipeline(StandardScaler(), model)


@register(
    "classification",
    "naive_bayes",
    "Bayes naïf",
    description="Très rapide.",
    implemented=True,
)
def naive_bayes(**params: Any) -> Any:
    from sklearn.naive_bayes import GaussianNB

    return GaussianNB(**params)


def _knn(name: str, params: dict[str, Any]) -> Any:
    """Voisins après mise à l'échelle. Recherche exhaustive (algorithm="brute") : pas d'arbre
    de recherche à sauvegarder, ce qui garde la sauvegarde skops simple ; rapide sur les
    tailles de l'atelier."""
    from sklearn import neighbors
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    return make_pipeline(StandardScaler(), getattr(neighbors, name)(algorithm="brute", **params))
