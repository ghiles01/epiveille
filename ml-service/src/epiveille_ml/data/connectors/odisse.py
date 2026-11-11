"""Odissé (Santé publique France) : urgences et SOS Médecins pour grippe. (Lot 1)

API : https://odisse.santepubliquefrance.fr/api/explore/v2.1/catalog/datasets/<jeu>/exports/csv
Attention : utiliser les jeux régionaux, les taux départementaux ne s'additionnent pas.
"""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from epiveille_ml.core.errors import NotImplementedYet
from epiveille_ml.data.connectors.base import BaseConnector

if TYPE_CHECKING:
    import pandas as pd

API_URL = "https://odisse.santepubliquefrance.fr/api/explore/v2.1/catalog/datasets"
DATASETS = {
    "grippe_region": "grippe-passages-urgences-et-actes-sos-medecin_reg",
}


class OdisseConnector(BaseConnector):
    source = "odisse"

    def fetch(self, as_of: date) -> pd.DataFrame:
        raise NotImplementedYet("Collecte Odissé", "lot 1")
