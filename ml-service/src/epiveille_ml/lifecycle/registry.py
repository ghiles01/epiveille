"""Registre des modèles (MLflow Model Registry). (Lot 3)"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from epiveille_ml.core.errors import NotImplementedYet

if TYPE_CHECKING:
    pass


CHAMPION = "champion"
CHALLENGER = "challenger"


def register_model(run_id: str, name: str) -> int:
    """Crée une nouvelle version du modèle name à partir d'un run. Renvoie le numéro."""
    raise NotImplementedYet("Enregistrement d'un modèle", "lot 3")


def get_champion(name: str) -> dict[str, Any] | None:
    """La version en service (alias "champion"), ou None."""
    raise NotImplementedYet("Lecture du champion", "lot 3")


def set_alias(name: str, version: int, alias: str) -> None:
    """Pose l'alias champion ou challenger sur une version."""
    raise NotImplementedYet("Alias de modèle", "lot 3")
