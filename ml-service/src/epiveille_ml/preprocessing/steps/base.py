"""Classe mère facultative des étapes de prétraitement."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pandas as pd


class BaseStep:
    """fit ne fait rien par défaut : les étapes qui n'apprennent rien n'ont qu'à coder transform."""

    def fit(self, df: pd.DataFrame) -> BaseStep:
        return self

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        raise NotImplementedError
