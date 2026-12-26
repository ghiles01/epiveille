"""Séparation entraînement / test. (Lot 2)

"random" et "stratified" sont codés (utilisés par l'exemple de l'étape 7).
Reste à coder : "temporal", indispensable pour les séries épidémiques.
"""

from __future__ import annotations

from math import ceil
from numbers import Real

import pandas as pd

from epiveille_ml.core.errors import DataValidationError
from epiveille_ml.data.epidemic import calendar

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
        if not time_column or time_column not in df.columns:
            raise DataValidationError("Indiquez une colonne temporelle existante.")
        if not isinstance(test_size, Real) or not 0 < test_size < 1:
            raise DataValidationError("test_size doit être strictement compris entre 0 et 1.")

        time = df[time_column]
        if time.isna().any():
            raise DataValidationError(f"Valeurs temporelles manquantes dans {time_column}.")

        # La semaine 202647 de Sentinelles correspond à 2026-S47 au format commun.
        text = time.astype(str).str.strip()
        if text.str.fullmatch(r"\d{4}(?:-S)?\d{2}").all():
            weeks = text.str.replace(r"^(\d{4})(\d{2})$", r"\1-S\2", regex=True)
            try:
                periods = weeks.map(calendar.monday)
            except ValueError as exc:
                raise DataValidationError(f"Semaine ISO invalide dans {time_column}.") from exc
        else:
            periods = pd.to_datetime(text, format="ISO8601", errors="coerce")
            if periods.isna().any() or not text.str.match(r"\d{4}-\d{2}-\d{2}").all():
                raise DataValidationError(f"Date invalide dans {time_column}.")
            periods = periods.dt.normalize()

        # Une période entière reste du même côté de la coupure pour toutes les régions.
        ordered = periods.reset_index(drop=True).sort_values(kind="stable")
        distinct = ordered.drop_duplicates()
        if len(distinct) < 2:
            raise DataValidationError("Il faut au moins deux périodes distinctes.")
        count = ceil(len(distinct) * test_size)
        if count >= len(distinct):
            raise DataValidationError("test_size ne laisse aucune période pour l'entraînement.")
        cutoff = distinct.iloc[-count]
        train = df.iloc[ordered[ordered < cutoff].index].copy()
        test = df.iloc[ordered[ordered >= cutoff].index].copy()
        return train, test

    from sklearn.model_selection import train_test_split

    stratify = df[target] if method == "stratified" else None
    train, test = train_test_split(df, test_size=test_size, random_state=seed, stratify=stratify)
    return train, test
