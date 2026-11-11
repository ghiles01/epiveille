"""Le cycle hebdomadaire de la plateforme. (Lots 1, 3, 4)"""

from prefect import flow

from epiveille_ml.core.errors import NotImplementedYet


@flow(name="weekly-cycle")
def weekly_cycle() -> None:
    """Étapes prévues :
    # 1. Collecter les nouvelles données (instantané)
    # 2. Contrôler leur qualité, s'arrêter en cas de problème
    # 3. Prévoir avec le modèle champion
    # 4. Analyser : anomalies, saisons semblables, règles déclenchées
    # 5. Comparer les prévisions passées aux vraies valeurs
    # 6. Surveiller l'erreur, la dérive, la stabilité
    # 7. Réentraîner si lifecycle/policy.py le demande
    # 8. Prévenir le backend (events.notify_backend) pour les alertes et le bulletin
    """
    raise NotImplementedYet("Flow weekly-cycle", "lots 1, 3, 4")
