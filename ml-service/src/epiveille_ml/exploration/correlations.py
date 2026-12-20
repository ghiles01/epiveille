"""Corrélations entre variables. (Lot 1)"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from epiveille_ml.core.errors import DataValidationError


def correlation_matrix(df: pd.DataFrame, method: str = "pearson") -> dict[str, Any]:
    """Matrice de corrélation des colonnes numériques (pearson ou spearman)."""

    # Vérification de la méthode
    if method not in {"pearson", "spearman"}:
        raise DataValidationError(f"Méthode de corrélation inconnue : {method}")

    # Sélection des variables numériques
    numeric_df = df.select_dtypes(include="number")
    numeric_df = numeric_df.replace([np.inf, -np.inf], np.nan)

    if numeric_df.shape[1] < 2:
        raise DataValidationError("Au moins deux colonnes numériques sont nécessaires.")

    if len(numeric_df) < 2:
        raise DataValidationError("Au moins deux observations sont nécessaires.")

    # Calcul de la matrice de corrélation
    matrix = numeric_df.corr(method=method, min_periods=2)

    # Nombre d'observations disponibles pour chaque paire
    valid = numeric_df.notna().astype(int)
    counts = valid.T @ valid

    # Conversion des résultats pour la sérialisation JSON
    values = [
        [round(float(value), 3) if np.isfinite(value) else None for value in row]
        for row in matrix.to_numpy()
    ]

    return {
        "method": method,
        "columns": numeric_df.columns.tolist(),
        "matrix": values,
        "counts": counts.to_numpy().tolist(),
    }


def target_correlations(df: pd.DataFrame, target: str) -> dict[str, float]:
    """Lien de chaque variable avec la variable à prédire."""

    # Vérification de la cible
    if target not in df.columns:
        raise DataValidationError(f"Colonne cible introuvable : {target}")

    # Sélection des variables numériques
    numeric_df = df.select_dtypes(include="number")
    numeric_df = numeric_df.replace([np.inf, -np.inf], np.nan)

    if target not in numeric_df.columns:
        raise DataValidationError("La variable cible doit être numérique.")

    if numeric_df.shape[1] < 2:
        raise DataValidationError("Au moins deux colonnes numériques sont nécessaires.")

    if numeric_df[target].nunique() < 2:
        raise DataValidationError(
            "La variable cible doit contenir au moins deux valeurs distinctes."
        )

    correlations = {}
    for column in numeric_df.columns.drop(target):
        pair = numeric_df[[column, target]].dropna()
        if len(pair) < 2:
            continue

        # La cible elle-même peut être constante sur les seules lignes communes.
        if pair[column].nunique() < 2 or pair[target].nunique() < 2:
            continue

        value = pair[column].corr(pair[target], method="pearson")
        if np.isfinite(value):
            correlations[column] = round(float(value), 3)

    return correlations
