"""Données prêtes à tracer (le dessin est fait par le frontend). (Lot 1)"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from epiveille_ml.core.errors import NotImplementedYet

if TYPE_CHECKING:
    import pandas as pd


CHART_KINDS = ("histogram", "boxplot", "scatter", "bar", "timeseries", "map")


def chart_data(df: pd.DataFrame, kind: str, x: str, y: str | None = None) -> dict[str, Any]:
    """Renvoie les points ou les comptages nécessaires au graphique demandé."""
    raise NotImplementedYet("Données de graphique", "lot 1")
