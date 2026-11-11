"""Recalcul de fin de saison : groupes de régions et de saisons. (Lot 4)"""

from prefect import flow

from epiveille_ml.core.errors import NotImplementedYet


@flow(name="season-end")
def season_end(season: str) -> None:
    """Étapes prévues :
    # 1. Recalculer les profils et les courbes avec la saison terminée
    # 2. Recalculer les groupes et mesurer leur stabilité
    # 3. Signaler les régions qui changent de groupe
    """
    raise NotImplementedYet("Flow season-end", "lot 4")
