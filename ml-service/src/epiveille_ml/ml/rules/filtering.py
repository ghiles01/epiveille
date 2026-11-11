"""Tri des règles : retirer les redondantes, garder les utiles. (Lot 4)"""

from __future__ import annotations

from typing import TYPE_CHECKING

from epiveille_ml.core.errors import NotImplementedYet

if TYPE_CHECKING:
    import pandas as pd


def filter_rules(
    rules: pd.DataFrame,
    consequents_of_interest: list[str] | None = None,
    remove_redundant: bool = True,
) -> pd.DataFrame:
    """Garde les règles dont la conséquence intéresse (hausse, entrée en épidémie)."""
    raise NotImplementedYet("Filtrage des règles", "lot 4")
