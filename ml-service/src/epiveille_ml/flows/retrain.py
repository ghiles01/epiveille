"""Réentraînement d'un modèle, puis comparaison au champion. (Lot 3)"""

from prefect import flow

from epiveille_ml.core.errors import NotImplementedYet


@flow(name="retrain")
def retrain(kind: str = "forecast", reason: str = "scheduled") -> None:
    """Étapes prévues :
    # 1. Construire les données d'entraînement à jour
    # 2. Entraîner le challenger et l'enregistrer (lifecycle/tracking.py)
    # 3. Le comparer au champion sur les mêmes données (lifecycle/promotion.py)
    # 4. S'il gagne, le proposer à l'administrateur (alias challenger)
    """
    raise NotImplementedYet("Flow retrain", "lot 3")
