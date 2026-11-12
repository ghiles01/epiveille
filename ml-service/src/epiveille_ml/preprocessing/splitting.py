"""Séparation entraînement / test. (Lot 2)

"random" et "stratified" sont codés (utilisés par l'exemple de l'étape 7).
Reste à coder : "temporal", indispensable pour les séries épidémiques.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from epiveille_ml.core.errors import DataValidationError, NotImplementedYet

if TYPE_CHECKING:
    import pandas as pd


SPLIT_METHODS = ("random", "stratified", "temporal")


def split(
    df: pd.DataFrame,
    target: str,
    method: str = "random",
    test_size: float = 0.2,
    time_column: str | None = None,
    seed: int = 42,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Renvoie (entraînement, test).

    "stratified" : mêmes proportions de chaque classe dans les deux parties.
    "temporal" : le test est la fin de la période (rien du futur dans l'entraînement).
    """
    if method not in SPLIT_METHODS:
        raise DataValidationError(f"Méthode de séparation inconnue : {method}")
    if method == "temporal":
        raise NotImplementedYet("Séparation temporelle", "lot 2")

    from sklearn.model_selection import train_test_split

    stratify = df[target] if method == "stratified" else None
    train, test = train_test_split(df, test_size=test_size, random_state=seed, stratify=stratify)
    return train, test
