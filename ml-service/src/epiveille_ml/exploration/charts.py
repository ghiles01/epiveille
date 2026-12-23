"""Données prêtes à tracer (le dessin est fait par le frontend). (Lot 1)"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from epiveille_ml.core.errors import DataValidationError
from epiveille_ml.data.epidemic import calendar

CHART_KINDS = ("histogram", "boxplot", "scatter", "bar", "timeseries", "map")


def chart_data(df: pd.DataFrame, kind: str, x: str, y: str | None = None) -> dict[str, Any]:
    """Renvoie les points ou les comptages nécessaires au graphique demandé."""

    # Validation des paramètres
    if kind not in CHART_KINDS:
        raise DataValidationError(f"Type de graphique inconnu : {kind}")

    if x not in df.columns:
        raise DataValidationError(f"Colonne introuvable : {x}")

    if kind in {"scatter", "timeseries", "map"}:
        if y is None:
            raise DataValidationError("Une deuxième colonne est nécessaire.")

        if y not in df.columns:
            raise DataValidationError(f"Colonne introuvable : {y}")

        if x == y:
            raise DataValidationError("Les deux colonnes doivent être différentes.")

    if df.empty:
        raise DataValidationError("Le jeu de données est vide.")

    data: Any

    # Préparation des données numériques
    if kind in {"histogram", "boxplot"}:
        series = pd.to_numeric(df[x], errors="coerce").dropna()
        series = series[np.isfinite(series)]

        if series.empty:
            raise DataValidationError(f"Aucune valeur numérique valide dans {x}.")

    # Histogramme
    if kind == "histogram":
        counts, edges = np.histogram(series, bins="auto")

        data = [
            {
                "lower": float(edges[i]),
                "upper": float(edges[i + 1]),
                "count": int(counts[i]),
            }
            for i in range(len(counts))
        ]

    # Boîte à moustaches
    elif kind == "boxplot":
        q1 = series.quantile(0.25)
        median = series.median()
        q3 = series.quantile(0.75)

        iqr = q3 - q1
        lower_bound = q1 - 1.5 * iqr
        upper_bound = q3 + 1.5 * iqr

        inliers = series[series.between(lower_bound, upper_bound)]
        outliers = series[~series.between(lower_bound, upper_bound)]

        data = {
            "q1": float(q1),
            "median": float(median),
            "q3": float(q3),
            "iqr": float(iqr),
            "lowerWhisker": float(inliers.min()),
            "upperWhisker": float(inliers.max()),
            "outliers": [float(value) for value in outliers],
        }

    # Nuage de points
    elif kind == "scatter":
        points = df[[x, y]].apply(pd.to_numeric, errors="coerce")
        points = points.replace([np.inf, -np.inf], np.nan).dropna()

        if points.empty:
            raise DataValidationError("Aucun couple de valeurs numériques valide.")

        data = [
            {"x": float(x_value), "y": float(y_value)}
            for x_value, y_value in points.itertuples(index=False, name=None)
        ]

    # Diagramme en barres
    elif kind == "bar":
        series = df[x].dropna()

        if series.empty:
            raise DataValidationError(f"Aucune valeur disponible dans {x}.")

        counts = series.value_counts()

        data = [
            {
                "label": str(label),
                "count": int(count),
                "percentage": round(int(count) / len(series) * 100, 3),
            }
            for label, count in counts.items()
            if count > 0
        ]

    # Série temporelle
    elif kind == "timeseries":
        points = df[[x, y]].dropna().copy()
        points[y] = pd.to_numeric(points[y], errors="coerce")
        points = points.dropna()
        points = points[np.isfinite(points[y])]

        if points.empty:
            raise DataValidationError("Aucune donnée temporelle exploitable.")

        # Sentinelles fournit 202647, parfois lu comme 202647.0 en présence de trous.
        text = points[x].astype(str).str.strip()
        weeks = text.str.replace(r"^(\d{4})(\d{2})(?:\.0+)?$", r"\1-S\2", regex=True)
        if weeks.str.fullmatch(r"\d{4}-S\d{2}").all():
            try:
                dates = weeks.map(calendar.monday)
            except ValueError as error:
                raise DataValidationError("Semaine ISO invalide.") from error
        else:
            # Éviter que pandas interprète les codes numériques comme des nanosecondes.
            if pd.api.types.is_numeric_dtype(points[x]):
                raise DataValidationError("Semaine ISO invalide.")
            dates = pd.to_datetime(text, format="mixed", errors="coerce")

            if dates.isna().any():
                raise DataValidationError("La colonne temporelle contient des dates invalides.")

        order = dates.argsort(kind="stable")
        points = points.iloc[order]

        data = [
            {"x": str(time_value), "y": float(value)}
            for time_value, value in points.itertuples(index=False, name=None)
        ]

    # Carte géographique
    elif kind == "map":
        points = df[[x, y]].dropna().copy()
        points[y] = pd.to_numeric(points[y], errors="coerce")
        points = points.dropna()
        points = points[np.isfinite(points[y])]

        if points.empty:
            raise DataValidationError("Aucune donnée géographique exploitable.")

        # Pandas peut lire un code entier comme 1.0 si la colonne contient des valeurs absentes.
        codes = points[x].astype(str).str.strip().str.replace(r"\.0+$", "", regex=True)
        if not codes.str.fullmatch(r"[0-9]{1,2}").all():
            raise DataValidationError("Les codes régionaux doivent contenir un ou deux chiffres.")

        # Vérifier les doublons après normalisation pour repérer aussi « 1 » et « 01 ».
        points[x] = codes.str.zfill(2)
        if points[x].duplicated().any():
            raise DataValidationError(
                "Plusieurs valeurs par région. Filtrez les données avant de tracer la carte."
            )

        data = [
            {"regionCode": region, "value": float(value)}
            for region, value in points.itertuples(index=False, name=None)
        ]

    return {
        "kind": kind,
        "x": x,
        "y": y,
        "data": data,
    }
