"""Profil d'un jeu de données. (Lot 1)"""

from __future__ import annotations

from typing import Any

import pandas as pd

from epiveille_ml.data.type_detection import detect_types


def profile_dataset(df: pd.DataFrame) -> dict[str, Any]:
    """Lignes, colonnes, types, valeurs manquantes et doublons, colonne par colonne."""

    # Dimensions du jeu de données
    row_count, column_count = df.shape
    total_cells = row_count * column_count

    # Détection des types
    column_types = detect_types(df)

    # Informations globales
    missing_counts = df.isna().sum()
    missing_count = int(missing_counts.sum())
    duplicate_rows = int(df.duplicated().sum())

    missing_percentage = round(missing_count / total_cells * 100, 3) if total_cells else 0.0

    # Profil de chaque colonne
    columns = []

    for column in df.columns:
        series = df[column]
        column_missing = int(missing_counts[column])

        columns.append(
            {
                "name": column,
                "type": column_types[column],
                "missingCount": column_missing,
                "missingPercentage": (
                    round(column_missing / row_count * 100, 3) if row_count else 0.0
                ),
                "uniqueCount": int(series.nunique()),
                "duplicateCount": int(series.dropna().duplicated().sum()),
            }
        )

    # Résultat destiné à l'API
    return {
        "rowCount": row_count,
        "columnCount": column_count,
        "missingCount": missing_count,
        "missingPercentage": missing_percentage,
        "duplicateRows": duplicate_rows,
        "columns": columns,
    }
