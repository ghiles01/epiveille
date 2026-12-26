"""Statistiques descriptives. (Lot 1)"""

from __future__ import annotations

import math
from typing import Any

import pandas as pd

from epiveille_ml.data.type_detection import BOOLEAN_VALUES, detect_types


def describe_columns(df: pd.DataFrame) -> dict[str, Any]:
    """Moyenne, médiane, quartiles pour les nombres ; valeurs fréquentes pour les catégories."""

    statistics = {}
    column_types = detect_types(df)

    for column in df.columns:
        series = df[column].dropna()
        column_type = column_types[column]

        # Statistiques des variables numériques
        if column_type == "number":
            numeric = pd.to_numeric(series, errors="coerce").dropna()
            numeric = numeric[~numeric.isin([math.inf, -math.inf])]

            if numeric.empty:
                continue

            values = {
                "mean": numeric.mean(),
                "median": numeric.median(),
                "q1": numeric.quantile(0.25),
                "q3": numeric.quantile(0.75),
                "min": numeric.min(),
                "max": numeric.max(),
                "std": numeric.std(),
            }

            statistics[column] = {
                "type": column_type,
                "count": int(numeric.count()),
                **{
                    key: (
                        round(float(value), 3) if pd.notna(value) and math.isfinite(value) else None
                    )
                    for key, value in values.items()
                },
            }

        # Statistiques des variables catégorielles et booléennes
        elif column_type in {"category", "boolean"}:
            if column_type == "boolean" and not pd.api.types.is_bool_dtype(series):
                series = series.astype(str).str.strip().str.lower().map(BOOLEAN_VALUES)

            counts = series.value_counts()
            total = len(series)

            frequencies = [
                {
                    "value": str(value),
                    "count": int(count),
                    "percentage": round(int(count) / total * 100, 3),
                }
                for value, count in counts.items()
                if count > 0
            ]

            statistics[column] = {
                "type": column_type,
                "count": total,
                "mode": [str(value) for value in series.mode()],
                "frequencies": frequencies,
            }

    return statistics
