"""Erreurs du service."""


class NotImplementedYet(Exception):
    """Ce qui n'est pas encore codé : l'API renvoie 501 avec ce message."""

    def __init__(self, what: str, task: str) -> None:
        super().__init__(f"Pas encore codé : {what} ({task})")
