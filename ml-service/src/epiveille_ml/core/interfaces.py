"""Interfaces communes : chaque famille de méthodes respecte la même forme.

Grâce à elles, l'atelier, le cycle de vie et l'agent manipulent tous les algorithmes
de la même façon, et une méthode peut être abandonnée sans casser le reste.
Les objets de scikit-learn respectent déjà la plupart de ces interfaces.
"""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING, Any, Protocol, runtime_checkable

if TYPE_CHECKING:
    import pandas as pd


@runtime_checkable
class SupervisedModel(Protocol):
    """Classification ou régression."""

    def fit(self, X: pd.DataFrame, y: pd.Series) -> SupervisedModel: ...

    def predict(self, X: pd.DataFrame) -> Any: ...


@runtime_checkable
class Forecaster(Protocol):
    """Prévision d'une série temporelle, avec incertitude.

    predict renvoie une ligne par horizon, avec une colonne par quantile
    (par exemple q10, q50, q90).
    """

    def fit(self, history: pd.DataFrame) -> Forecaster: ...

    def predict(
        self, horizon_weeks: int, quantiles: tuple[float, ...] = (0.1, 0.5, 0.9)
    ) -> pd.DataFrame: ...


@runtime_checkable
class ClusteringModel(Protocol):
    """Renvoie un numéro de groupe par ligne (-1 = point de bruit, pour DBSCAN)."""

    def fit_predict(self, X: pd.DataFrame) -> Any: ...


@runtime_checkable
class RuleMiner(Protocol):
    """Renvoie une ligne par règle : antecedents, consequents, support, confidence, lift."""

    def mine(self, transactions: pd.DataFrame) -> pd.DataFrame: ...


@runtime_checkable
class AnomalyDetector(Protocol):
    """score : plus il est élevé, plus l'observation est anormale."""

    def fit(self, X: pd.DataFrame) -> AnomalyDetector: ...

    def score(self, X: pd.DataFrame) -> Any: ...


@runtime_checkable
class PreprocessingStep(Protocol):
    """Une étape de prétraitement : apprise sur l'entraînement, appliquée partout."""

    def fit(self, df: pd.DataFrame) -> PreprocessingStep: ...

    def transform(self, df: pd.DataFrame) -> pd.DataFrame: ...


@runtime_checkable
class Explainer(Protocol):
    """Renvoie une explication sérialisable en JSON."""

    def explain(self, model: Any, X: pd.DataFrame) -> dict[str, Any]: ...


@runtime_checkable
class Connector(Protocol):
    """Une source de données externe (Sentinelles, Odissé…)."""

    source: str

    def fetch(self, as_of: date) -> pd.DataFrame: ...
