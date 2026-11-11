"""Analyse lancée depuis l'atelier, exécutée en arrière-plan. (Lots 2, 4)"""

from prefect import flow

from epiveille_ml.core.errors import NotImplementedYet


@flow(name="analysis-job")
def analysis_job(analysis_id: int) -> None:
    """Étapes prévues :
    # 1. Charger l'analyse (données, recette, méthode, réglages)
    # 2. Appliquer la recette et lancer la méthode
    # 3. Enregistrer les résultats et les mesures (MLflow)
    # 4. Prévenir le backend que l'analyse est terminée
    """
    raise NotImplementedYet("Flow analysis-job", "lots 2, 4")
