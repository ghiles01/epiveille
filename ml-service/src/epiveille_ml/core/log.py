"""Format commun des messages du service."""

import logging


def setup_logging(level: str = "INFO") -> None:
    """À appeler une fois, au démarrage."""
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s %(name)s : %(message)s",
    )
