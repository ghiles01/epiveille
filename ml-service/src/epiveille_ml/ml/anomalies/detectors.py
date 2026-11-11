"""Détecteurs d'anomalies. (Lot 4)"""

from __future__ import annotations

from typing import Any

from epiveille_ml.core.errors import NotImplementedYet
from epiveille_ml.core.registry import Param, register


@register(
    "anomalies",
    "isolation_forest",
    "Isolation Forest",
    description="Isole rapidement les points atypiques.",
    params=(
        Param("contamination", "float", 0.05, "Part d'anomalies attendue", min=0.001, max=0.5),
        Param("random_state", "int", 42, "Graine aléatoire"),
    ),
)
def isolation_forest(**params: Any) -> Any:
    raise NotImplementedYet("Isolation Forest", "lot 4")


@register(
    "anomalies",
    "lof",
    "LOF",
    description="Compare la densité d'un point à celle de ses voisins.",
    params=(
        Param("n_neighbors", "int", 20, "Nombre de voisins", min=2),
        Param("contamination", "float", 0.05, "Part d'anomalies attendue", min=0.001, max=0.5),
    ),
)
def lof(**params: Any) -> Any:
    raise NotImplementedYet("LOF", "lot 4")


@register(
    "anomalies",
    "one_class_svm",
    "SVM à une classe",
    description="Apprend la frontière des situations normales.",
    params=(Param("nu", "float", 0.05, "Part d'anomalies attendue (nu)", min=0.001, max=1.0),),
)
def one_class_svm(**params: Any) -> Any:
    raise NotImplementedYet("SVM à une classe", "lot 4")
