"""Lecture des jeux de données. (Lot 1)"""

from __future__ import annotations

import codecs
from pathlib import Path

import pandas as pd

from epiveille_ml.core.errors import NotImplementedYet
from epiveille_ml.data import demo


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

    if Path(path).suffix.lower() == ".xlsx":
        return pd.read_excel(path, engine="openpyxl")

    if encoding is None:
        with open(path, "rb") as file:
            prefix = file.read(4)

        # La signature UTF-32 LE commence par les deux octets de la signature UTF-16 LE.
        if prefix.startswith((codecs.BOM_UTF32_LE, codecs.BOM_UTF32_BE)):
            encoding = "utf-32"
        elif prefix.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
            encoding = "utf-16"
        elif prefix.startswith(codecs.BOM_UTF8):
            encoding = "utf-8-sig"

    # Première passe : repérer les codes avant que pandas supprime les zéros initiaux.
    csv_encoding = encoding or "utf-8"
    try:
        raw = pd.read_csv(path, sep=sep, encoding=csv_encoding, engine="python", dtype=str)
    except UnicodeDecodeError:
        if encoding is not None:
            raise
        csv_encoding = "cp1252"
        raw = pd.read_csv(path, sep=sep, encoding=csv_encoding, engine="python", dtype=str)

    text_columns = {
        col: str for col in raw if raw[col].str.strip().str.fullmatch(r"0\d+", na=False).any()
    }
    del raw

    # Seconde passe : laisser pandas déduire les types des autres colonnes.
    return pd.read_csv(path, sep=sep, encoding=csv_encoding, engine="python", dtype=text_columns)
