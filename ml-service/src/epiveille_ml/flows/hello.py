"""Flow de démonstration : vérifie que le worker et Prefect communiquent."""

from prefect import flow, get_run_logger


@flow(name="hello")
def hello(name: str = "EpiVeille") -> str:
    """Écrit un message dans les journaux de Prefect."""
    logger = get_run_logger()
    message = f"Bonjour {name} : le worker fonctionne."
    logger.info(message)
    return message
