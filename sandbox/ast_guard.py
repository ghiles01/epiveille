"""Analyse du code avant exécution : refuse tout ce qui est dangereux.

À implémenter par le lot 5. Règles prévues :
- imports autorisés seulement : pandas, numpy, matplotlib, seaborn, math, statistics ;
- interdits : open, exec, eval, compile, __import__, getattr sur des noms privés,
  accès aux attributs commençant par « __ » ;
- taille maximale du code.
"""


class ForbiddenCodeError(Exception):
    """Levée quand le code contient une instruction interdite."""


def check(code: str) -> None:
    """Lève ForbiddenCodeError si le code n'est pas autorisé."""
    raise NotImplementedError("À implémenter par le lot 5.")
