"""Réponse de l'atelier après l'import d'un fichier."""

from typing import Literal

from epiveille_ml.api.schemas.common import ApiModel


class DatasetSummaryOut(ApiModel):
    """Résumé d'un jeu de données pour le catalogue."""

    id: int
    name: str
    origin: Literal["UPLOADED", "COLLECTED"]
    latest_version: int
    description: str
