"""Lecture des jeux de données. (Lot 1)"""

from __future__ import annotations

from typing import TYPE_CHECKING

from epiveille_ml.core.errors import NotImplementedYet
from epiveille_ml.data import demo

if TYPE_CHECKING:
    import pandas as pd


def load_dataset(ref: str) -> pd.DataFrame:
    """Le tableau désigné par une référence.

    "demo:<clé>" : jeu de démonstration (data/demo.py), déjà disponible.
    Autre référence : jeu importé par un utilisateur (lot 1), par exemple "ds:<id>".
    """
    if ref.startswith(demo.PREFIX):
        return demo.load_demo(ref)
    raise NotImplementedYet("Lecture d'un jeu importé", "lot 1")


def read_table(path: str, sep: str | None = None, encoding: str | None = None) -> pd.DataFrame:
    """Lit un CSV ou un Excel. Si sep ou encoding est absent, il est détecté."""
    raise NotImplementedYet("Lecture d'un fichier importé", "lot 1")
