"""Erreurs propres à la plateforme.

L'API les transforme en réponses HTTP (api/errors.py) :
    NotFoundError        -> 404
    DataValidationError  -> 422 (InvalidParamsError aussi)
    NotImplementedYet    -> 501
"""


class EpiVeilleError(Exception):
    """Classe mère de toutes les erreurs de la plateforme."""


class NotFoundError(EpiVeilleError):
    """L'élément demandé (algorithme, jeu de données…) n'existe pas."""


class UnknownAlgorithmError(NotFoundError, KeyError):
    """Algorithme absent du registre. Hérite aussi de KeyError, pour le code existant."""

    def __str__(self) -> str:
        # KeyError ajoute des guillemets autour du message : on les retire.
        return str(self.args[0]) if self.args else ""


class DataValidationError(EpiVeilleError):
    """Les données reçues n'ont pas le format attendu."""


class InvalidParamsError(DataValidationError, ValueError):
    """Un réglage d'algorithme est inconnu, du mauvais type ou hors de ses bornes."""


class NotImplementedYet(NotImplementedError):
    """Une fonction du squelette pas encore codée.

    L'API la transforme automatiquement en réponse 501, avec ce message.
    Exemple : raise NotImplementedYet("Arbre de décision", "lot 2")
    """

    def __init__(self, what: str, lot: str) -> None:
        super().__init__(f"{what} : pas encore implémenté ({lot}).")
