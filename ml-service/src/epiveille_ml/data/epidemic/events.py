"""Table des événements, pour les règles d'association. (Lot 1)"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from epiveille_ml.core.errors import NotImplementedYet

if TYPE_CHECKING:
    import pandas as pd


def build_events(
    observations: pd.DataFrame, thresholds: dict[str, Any] | None = None
) -> pd.DataFrame:
    """Une ligne par région et semaine, avec la liste des événements observés.

    Exemples d'événements : "sentinelles_forte_hausse", "urgences_0_4_eleve",
    "fin_decembre", "voisine_en_epidemie", et les conséquences la semaine suivante.
    """
    raise NotImplementedYet("Table des événements", "lot 1")
