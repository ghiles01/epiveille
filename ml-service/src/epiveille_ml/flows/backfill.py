"""Chargement initial de l'historique. (Lot 1)"""

from prefect import flow

from epiveille_ml.core.errors import NotImplementedYet


@flow(name="backfill")
def backfill(first_season: str = "2015-2016") -> None:
    """Étapes prévues :
    # 1. Télécharger tout l'historique Sentinelles et Odissé
    # 2. Contrôler les données (data/validation.py)
    # 3. Enregistrer un instantané daté
    # 4. Construire les quatre jeux de données (data/epidemic)
    """
    raise NotImplementedYet("Flow backfill", "lot 1")
