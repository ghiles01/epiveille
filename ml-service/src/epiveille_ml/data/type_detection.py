"""Détection du type de chaque colonne d'un jeu de données. (Lot 1)"""

from __future__ import annotations

import pandas as pd
from pandas.api.types import (
    is_bool_dtype,
    is_datetime64_any_dtype,
    is_numeric_dtype,
)

COLUMN_TYPES = ("number", "category", "date", "text", "boolean")
BOOLEAN_VALUES = {
    "true": True,
    "oui": True,
    "yes": True,
    "false": False,
    "non": False,
    "no": False,
}


def detect_types(df: pd.DataFrame) -> dict[str, str]:
    """Renvoie {nom de colonne: type}, avec un type parmi COLUMN_TYPES."""

    column_types = {}

    for column in df.columns:
        series = df[column].dropna()

        # Colonne entièrement vide
        if series.empty:
            column_types[column] = "text"

        # Booléens natifs
        elif is_bool_dtype(series):
            column_types[column] = "boolean"

        # Variables numériques natives
        elif is_numeric_dtype(series):
            column_types[column] = "number"

        # Dates natives
        elif is_datetime64_any_dtype(series):
            column_types[column] = "date"

        # Variables catégorielles natives
        elif isinstance(series.dtype, pd.CategoricalDtype):
            column_types[column] = "category"

        else:
            values = series.astype(str).str.strip()

            # Booléens représentés sous forme de texte
            if values.str.lower().isin(BOOLEAN_VALUES.keys()).all():
                column_types[column] = "boolean"

            # Préserver les identifiants contenant des zéros initiaux
            elif values.str.fullmatch(r"0\d+").any():
                column_types[column] = "text"

            # Nombres représentés sous forme de texte
            elif pd.to_numeric(values, errors="coerce").notna().all():
                column_types[column] = "number"

            # Dates représentées sous forme de texte
            elif (
                values.str.contains(r"[-/]").all()
                and pd.to_datetime(values, format="mixed", errors="coerce").notna().all()
            ):
                column_types[column] = "date"

            # Catégories courtes et répétitives
            elif values.nunique() / len(values) <= 0.7 and values.str.len().mean() <= 30:
                column_types[column] = "category"

            # Texte libre
            else:
                column_types[column] = "text"

    return column_types
