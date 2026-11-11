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
