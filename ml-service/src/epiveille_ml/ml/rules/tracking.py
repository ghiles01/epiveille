"""Suivi des règles d'une extraction à l'autre. (Lot 4)"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from epiveille_ml.core.errors import NotImplementedYet

if TYPE_CHECKING:
    import pandas as pd


def compare_rule_sets(old: pd.DataFrame, new: pd.DataFrame) -> dict[str, Any]:
    """Règles apparues, disparues, et dont la confiance a beaucoup changé."""
    raise NotImplementedYet("Suivi des règles", "lot 4")
