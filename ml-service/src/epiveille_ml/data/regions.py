"""Les 13 régions métropolitaines et leurs voisines (reference/regions.csv)."""

from __future__ import annotations

import csv
from functools import cache
from pathlib import Path

# src/epiveille_ml/data/ -> racine du dépôt. Dans le conteneur, le dossier reference/ est
# monté en /reference (voir docker-compose.yml).
REGIONS_FILE = Path(__file__).resolve().parents[4] / "reference" / "regions.csv"


@cache
def regions() -> dict[str, str]:
    """Code INSEE -> nom de la région."""
    return {row["code"]: row["name"] for row in _rows()}


@cache
def neighbors() -> dict[str, tuple[str, ...]]:
    """Code INSEE -> codes des régions voisines (la Corse n'en a pas)."""
    return {
        row["code"]: tuple(code for code in row["neighbors"].split(";") if code) for row in _rows()
    }


def _rows() -> list[dict[str, str]]:
    with REGIONS_FILE.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))
