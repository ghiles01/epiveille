"""Rejeu d'une saison passée, pour la démonstration. (Lot 3)"""

from prefect import flow

from epiveille_ml.core.errors import NotImplementedYet


@flow(name="replay")
def replay(season: str, pause_seconds: float = 0.0) -> None:
    """Étapes prévues :
    # 1. Pour chaque semaine de la saison : with clock.simulated(date):
    # 2.   lancer le cycle hebdomadaire sur le schéma replay
    # 3. Faire une pause entre deux semaines (pause_seconds) pour la démonstration
    """
    raise NotImplementedYet("Flow replay", "lot 3")
