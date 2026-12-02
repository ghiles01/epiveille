"""Classe mère des sources de données externes."""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pandas as pd


class BaseConnector(ABC):
    """Une source : sait télécharger ses données telles qu'elles étaient connues à une date."""

    source: str

    @abstractmethod
    def fetch(self, as_of: date) -> pd.DataFrame:
        """Renvoie les données au format commun :
        region_code, week (AAAA-Sxx), indicator, age_group, value.
        """


COMMON_COLUMNS = ["region_code", "week", "indicator", "age_group", "value"]

# Les 13 régions métropolitaines (codes INSEE 2016, reference/regions.csv). Les sources
# couvrent parfois aussi l'outre-mer : la plateforme se limite à la métropole.
METROPOLE_REGIONS = frozenset(
    {"11", "24", "27", "28", "32", "44", "52", "53", "75", "76", "84", "93", "94"}
)


def iso_week(day: date) -> str:
    """La semaine ISO d'une date, au format commun : 2026-11-29 donne "2026-S48"."""
    year, week, _ = day.isocalendar()
    return f"{year}-S{week:02d}"
