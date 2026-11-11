"""Date du jour de la plateforme : réelle en production, simulée pendant un rejeu.

Règle : ne jamais appeler date.today() ou datetime.now() dans le code métier.
Toujours passer par today(), sinon le rejeu d'une saison passée devient impossible.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import date

_as_of: ContextVar[date | None] = ContextVar("as_of", default=None)


def today() -> date:
    """La date « actuelle » : la vraie, ou celle simulée par le rejeu."""
    return _as_of.get() or date.today()


@contextmanager
def simulated(as_of: date) -> Iterator[None]:
    """Fait comme si on était le jour as_of, le temps du bloc with.

    Exemple :
        with simulated(date(2024, 1, 15)):
            weekly_cycle()  # ne voit que les données connues le 15 janvier 2024
    """
    token = _as_of.set(as_of)
    try:
        yield
    finally:
        _as_of.reset(token)
