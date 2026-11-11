"""Nouvelle extraction mensuelle des règles d'association. (Lot 4)"""

from prefect import flow

from epiveille_ml.core.errors import NotImplementedYet


@flow(name="monthly-rules")
def monthly_rules() -> None:
    """Étapes prévues :
    # 1. Extraire les règles sur tout l'historique et sur une fenêtre récente
    # 2. Comparer à l'extraction précédente (ml/rules/tracking.py)
    # 3. Signaler les règles validées qui perdent leur fiabilité
    """
    raise NotImplementedYet("Flow monthly-rules", "lot 4")
