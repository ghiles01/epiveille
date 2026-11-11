"""Envoie du code à la sandbox avec les données nécessaires, et récupère le résultat.

La sandbox n'a accès ni à Internet ni à la base : c'est ce service qui lui transmet
les données. (Lot 5)
"""

from __future__ import annotations

from typing import Any

from epiveille_ml.core.errors import NotImplementedYet


def run_code(code: str, dataset_id: int, version: int, timeout_seconds: int = 10) -> dict[str, Any]:
    """Renvoie {"stdout": ..., "tables": [...], "images": [base64...]}."""
    raise NotImplementedYet("Exécution de code Python", "lot 5")
