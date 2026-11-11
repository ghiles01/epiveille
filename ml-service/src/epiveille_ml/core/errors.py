"""Erreurs propres à la plateforme."""


class EpiVeilleError(Exception):
    """Classe mère de toutes les erreurs de la plateforme."""


class DataValidationError(EpiVeilleError):
    """Les données reçues n'ont pas le format attendu."""


class NotImplementedYet(NotImplementedError):
    """Une fonction du squelette pas encore codée.

    L'API la transforme automatiquement en réponse 501, avec ce message.
    Exemple : raise NotImplementedYet("Forêt aléatoire", "lot 2")
    """

    def __init__(self, what: str, lot: str) -> None:
        super().__init__(f"{what} : pas encore implémenté ({lot}).")
