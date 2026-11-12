"""Jeux de données de démonstration, fournis avec scikit-learn (aucun téléchargement).

Ils servent à l'exemple complet de l'étape 7, en attendant les jeux importés (lot 1).
Référence d'un jeu de démonstration : "demo:<clé>", par exemple "demo:breast_cancer".
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from functools import cache
from typing import TYPE_CHECKING, Literal

from epiveille_ml.core.errors import NotFoundError

if TYPE_CHECKING:
    import pandas as pd

PREFIX = "demo:"


@dataclass(frozen=True)
class DemoDataset:
    key: str
    label: str
    task: Literal["classification", "regression"]
    target: str
    description: str
    source: str

    @property
    def ref(self) -> str:
        """Référence à envoyer à l'API, par exemple "demo:breast_cancer"."""
        return PREFIX + self.key


def _breast_cancer() -> pd.DataFrame:
    from sklearn.datasets import load_breast_cancer

    df = load_breast_cancer(as_frame=True).frame.copy()
    # Dans scikit-learn, 0 = maligne et 1 = bénigne.
    df["diagnostic"] = df.pop("target").map({0: "maligne", 1: "bénigne"})
    return df


def _diabetes() -> pd.DataFrame:
    from sklearn.datasets import load_diabetes

    return load_diabetes(as_frame=True).frame.rename(columns={"target": "progression"})


_DATASETS: dict[str, tuple[DemoDataset, Callable[[], pd.DataFrame]]] = {
    "breast_cancer": (
        DemoDataset(
            key="breast_cancer",
            label="Tumeurs du sein (diagnostic)",
            task="classification",
            target="diagnostic",
            description="569 biopsies décrites par 30 mesures de noyaux cellulaires. "
            "Prédire si la tumeur est maligne ou bénigne.",
            source="Wisconsin Diagnostic Breast Cancer (UCI), via scikit-learn",
        ),
        _breast_cancer,
    ),
    "diabetes": (
        DemoDataset(
            key="diabetes",
            label="Diabète (progression à un an)",
            task="regression",
            target="progression",
            description="442 patients décrits par 10 mesures (âge, IMC, tension, analyses "
            "sanguines, déjà centrées). Prédire la progression de la maladie à un an.",
            source="Efron et al. (2004), via scikit-learn",
        ),
        _diabetes,
    ),
}


def list_demos() -> list[DemoDataset]:
    return [dataset for dataset, _ in _DATASETS.values()]


def get_demo(ref: str) -> DemoDataset:
    """Accepte "demo:breast_cancer" ou "breast_cancer"."""
    return _DATASETS[_key(ref)][0]


def load_demo(ref: str) -> pd.DataFrame:
    """Le tableau du jeu. Une copie : le modifier ne change pas le cache."""
    return _load(_key(ref)).copy()


def _key(ref: str) -> str:
    key = ref.removeprefix(PREFIX)
    if key not in _DATASETS:
        raise NotFoundError(f"Jeu de démonstration inconnu : {ref}")
    return key


@cache
def _load(key: str) -> pd.DataFrame:
    return _DATASETS[key][1]()
