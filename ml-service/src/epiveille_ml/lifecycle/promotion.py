"""Champion contre challenger : le nouveau modèle ne remplace l'ancien que s'il fait mieux."""

from __future__ import annotations


def challenger_wins(
    champion_score: float,
    challenger_score: float,
    higher_is_better: bool = False,
    min_improvement: float = 0.0,
) -> bool:
    """Vrai si le challenger améliore le score d'au moins min_improvement (en proportion).

    Exemple avec une erreur (plus bas = mieux) : champion 10, challenger 9,
    min_improvement 0.05 -> amélioration de 10 % -> True.
    """
    if champion_score == 0:
        return challenger_score > 0 if higher_is_better else False
    if higher_is_better:
        gain = (challenger_score - champion_score) / abs(champion_score)
    else:
        gain = (champion_score - challenger_score) / abs(champion_score)
    return gain > min_improvement
