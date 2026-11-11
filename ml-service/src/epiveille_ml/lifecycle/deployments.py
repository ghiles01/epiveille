"""Mise en production des modèles de l'atelier. (Lot 3)"""

from __future__ import annotations

from typing import TYPE_CHECKING

from epiveille_ml.core.errors import NotImplementedYet

if TYPE_CHECKING:
    pass


def deploy_workshop_model(analysis_id: int, schedule: str) -> str:
    """Enregistre le modèle et sa recette, et programme son réentraînement.

    schedule : expression cron (ex. "0 6 * * 4" = chaque jeudi à 6 h).
    Renvoie le nom du modèle dans le registre.
    """
    raise NotImplementedYet("Mise en production", "lot 3")
