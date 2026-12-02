"""Chargement initial de l'historique. (Lot 1)

Lancement : interface Prefect (http://localhost:4200, Deployments > backfill > Run)
ou : docker compose exec worker prefect deployment run "backfill/backfill"
"""

from prefect import flow, get_run_logger

from epiveille_ml.data.collect import SOURCES, collect


@flow(name="backfill")
def backfill() -> list[dict]:
    """Télécharge tout l'historique de chaque source et l'enregistre dans un instantané.

    Fait : Sentinelles (un seul fichier contient tout l'historique depuis 1984).
    Reste à faire : Odissé, contrôle des données (data/validation.py),
    construction des quatre jeux (data/epidemic).
    """
    logger = get_run_logger()
    results = []
    for source in SOURCES:
        result = collect(source)
        logger.info(
            "%s : instantané n°%s %s, %s lignes jusqu'à %s",
            source,
            result.snapshot_id,
            "créé" if result.created else "inchangé",
            result.rows,
            result.last_week,
        )
        results.append(
            {"source": source, "snapshotId": result.snapshot_id, "created": result.created}
        )
    return results
