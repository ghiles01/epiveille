"""Suivi des expériences dans MLflow. (Lot 3)"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from epiveille_ml.core.errors import NotImplementedYet

if TYPE_CHECKING:
    pass


def log_run(
    experiment: str,
    params: dict[str, Any],
    metrics: dict[str, float],
    tags: dict[str, str] | None = None,
    model: Any = None,
) -> str:
    """Enregistre un entraînement ou une analyse. Renvoie l'identifiant du run MLflow.

    Toujours mettre en tags : dataset_id, dataset_version, recipe (JSON), as_of.
    """
    raise NotImplementedYet("Suivi MLflow", "lot 3")
