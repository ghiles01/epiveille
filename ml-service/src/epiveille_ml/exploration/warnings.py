"""Avertissements automatiques sur un jeu de données. (Lot 1)"""

from __future__ import annotations

from typing import Any

import pandas as pd

from epiveille_ml.core.errors import DataValidationError


def detect_warnings(df: pd.DataFrame, target: str | None = None) -> list[dict[str, Any]]:
    """Colonnes constantes ou dupliquées, beaucoup de manquants, classes déséquilibrées."""

    warnings = []

    # Seuils de détection
    missing_threshold = 30
    imbalance_threshold = 80

    # Vérification de la variable cible
    if target is not None and target not in df.columns:
        raise DataValidationError(f"Colonne cible introuvable : {target}")

    if df.empty:
        return warnings

    # Détection des colonnes constantes et des valeurs manquantes
    for column in df.columns:
        series = df[column]

        # Colonne constante
        if series.nunique() == 1:
            warnings.append(
                {
                    "type": "constant",
                    "column": column,
                    "message": "La colonne contient une seule valeur distincte.",
                }
            )

        # Pourcentage de valeurs manquantes
        missing_percentage = float(series.isna().mean() * 100)

        if missing_percentage >= missing_threshold:
            percentage = round(missing_percentage, 3)

            warnings.append(
                {
                    "type": "highMissing",
                    "column": column,
                    "percentage": percentage,
                    "message": f"{percentage} % des valeurs sont manquantes.",
                }
            )

    # Détection des colonnes dupliquées
    for i, column in enumerate(df.columns):
        for previous in df.columns[:i]:
            if df[column].equals(df[previous]):
                warnings.append(
                    {
                        "type": "duplicate",
                        "column": column,
                        "duplicateOf": previous,
                        "message": f"La colonne est identique à {previous}.",
                    }
                )
                break

    # Détection du déséquilibre des classes
    if target is not None:
        series = df[target].dropna()

        if series.nunique() >= 2:
            distribution = series.value_counts(normalize=True) * 100

            majority_class = str(distribution.idxmax())
            majority_percentage = float(distribution.max())

            if majority_percentage >= imbalance_threshold:
                percentage = round(majority_percentage, 3)

                warnings.append(
                    {
                        "type": "classImbalance",
                        "column": target,
                        "majorityClass": majority_class,
                        "percentage": percentage,
                        "message": (
                            f"La classe {majority_class} représente "
                            f"{percentage} % des observations."
                        ),
                    }
                )

    return warnings
