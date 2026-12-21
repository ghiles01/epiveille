"""Lecture des jeux de données. (Lot 1)"""

from __future__ import annotations

import codecs
import csv
import re
from pathlib import Path
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile

import pandas as pd

from epiveille_ml.core.errors import DataValidationError, NotFoundError
from epiveille_ml.data import demo
from epiveille_ml.storage import files


def load_dataset(ref: str) -> pd.DataFrame:
    """Le tableau désigné par une référence.

    "demo:<clé>" : jeu de démonstration (data/demo.py), déjà disponible.
    Autre référence : jeu importé par un utilisateur (lot 1), par exemple "ds:<id>".
    """
    if ref.startswith(demo.PREFIX):
        return demo.load_demo(ref)
    if not re.fullmatch(r"ds:[1-9][0-9]*", ref):
        raise DataValidationError("Référence invalide. Format attendu : ds:<id>.")
    try:
        dataset_id = int(ref[3:])
    except ValueError as error:
        raise DataValidationError("Identifiant trop long.") from error
    directory = files.dataset_path(dataset_id, 1).parent
    # Une référence sans version désigne la dernière version publiée.
    versions = (
        int(path.stem[1:])
        for path in directory.glob("v*.parquet")
        if re.fullmatch(r"v[1-9][0-9]*", path.stem) and path.is_file()
    )
    latest = max(versions, default=None)
    if latest is None:
        raise NotFoundError(f"Jeu de données {dataset_id} introuvable.")
    return files.load_dataset(dataset_id, latest)


def read_table(path: str, sep: str | None = None, encoding: str | None = None) -> pd.DataFrame:
    """Lit un CSV ou un Excel. Si sep ou encoding est absent, il est détecté."""

    # Lire l'en-tête comme une ligne ordinaire avant que pandas renomme les doublons.
    is_excel = Path(path).suffix.lower() == ".xlsx"
    if is_excel:
        try:
            raw = pd.read_excel(path, engine="openpyxl", header=None, dtype=str, na_filter=False)
        except (BadZipFile, KeyError, ParseError, ValueError) as error:
            raise DataValidationError("Le fichier Excel est invalide ou endommagé.") from error
    else:
        if encoding is None:
            with open(path, "rb") as file:
                prefix = file.read(4)

            # La signature UTF-32 LE commence comme celle d'UTF-16 LE.
            if prefix.startswith((codecs.BOM_UTF32_LE, codecs.BOM_UTF32_BE)):
                encoding = "utf-32"
            elif prefix.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
                encoding = "utf-16"
            elif prefix.startswith(codecs.BOM_UTF8):
                encoding = "utf-8-sig"

        csv_encoding = encoding or "utf-8"
        while True:
            delimiter = sep
            try:
                if delimiter is None:
                    with open(path, encoding=csv_encoding, newline="") as file:
                        header = next((line for line in file if line.strip()), "")
                    if not header:
                        raise DataValidationError("Le fichier CSV est vide.")
                    try:
                        delimiter = csv.Sniffer().sniff(header, delimiters=",;\t|").delimiter
                    except csv.Error:
                        # Un en-tête sans séparateur correspond à une colonne unique.
                        delimiter = ","

                raw = pd.read_csv(
                    path,
                    sep=delimiter,
                    encoding=csv_encoding,
                    engine="python",
                    header=None,
                    dtype=str,
                    na_filter=False,
                )
                break
            except UnicodeDecodeError:
                if encoding is not None or csv_encoding == "cp1252":
                    raise
                csv_encoding = "cp1252"
            except pd.errors.EmptyDataError as error:
                raise DataValidationError("Le fichier CSV est vide.") from error

    if raw.empty:
        raise DataValidationError("Le fichier est vide.")
    if raw.iloc[0].duplicated().any():
        raise DataValidationError("Le jeu de données contient des colonnes dupliquées.")

    # Conserver les codes par position, sans imposer de type aux autres colonnes.
    text_columns = {
        col: str
        for col in raw
        if raw[col].iloc[1:].str.strip().str.fullmatch(r"0\d+", na=False).any()
    }
    del raw

    if is_excel:
        return pd.read_excel(path, engine="openpyxl", dtype=text_columns)
    return pd.read_csv(
        path, sep=delimiter, encoding=csv_encoding, engine="python", dtype=text_columns
    )
