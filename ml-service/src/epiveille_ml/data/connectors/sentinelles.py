"""Réseau Sentinelles : incidence hebdomadaire vue en médecine générale. (Lot 1)

Site : https://www.sentiweb.fr (rubrique Données)
"""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from epiveille_ml.core.errors import NotImplementedYet
from epiveille_ml.data.connectors.base import BaseConnector

if TYPE_CHECKING:
    import pandas as pd

# Numéros d'indicateur du réseau Sentinelles (à vérifier sur le site).
INDICATORS = {
    "syndrome_grippal": 3,
    "diarrhee_aigue": 6,
}


class SentinellesConnector(BaseConnector):
    source = "sentinelles"

    def fetch(self, as_of: date) -> pd.DataFrame:
        raise NotImplementedYet("Collecte Sentinelles", "lot 1")
