"""Réentraînement des modèles de l'atelier mis en production. (Lot 3)"""

from prefect import flow

from epiveille_ml.core.errors import NotImplementedYet


@flow(name="deployed-models")
def deployed_models() -> None:
    """Étapes prévues :
    # 1. Lister les modèles déployés dont le calendrier tombe aujourd'hui
    # 2. Les réentraîner avec leur recette sur la dernière version des données
    # 3. Comparer au champion et proposer la mise en service
    """
    raise NotImplementedYet("Flow deployed-models", "lot 3")
