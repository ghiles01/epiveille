"""Lecture des fichiers importés (CSV, Excel). (Lot 1)"""

from __future__ import annotations

from typing import TYPE_CHECKING

from epiveille_ml.core.errors import NotImplementedYet

if TYPE_CHECKING:
    import pandas as pd


def read_table(path: str, sep: str | None = None, encoding: str | None = None) -> pd.DataFrame:
    """Lit un CSV ou un Excel. Si sep ou encoding est absent, il est détecté."""
    raise NotImplementedYet("Lecture d'un fichier importé", "lot 1")
