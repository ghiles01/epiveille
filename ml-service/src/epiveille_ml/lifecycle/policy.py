"""Quand faut-il réentraîner ou recalculer ? Les seuils sont dans config/settings.yaml."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from epiveille_ml.core.config import get_settings
from epiveille_ml.core.errors import NotImplementedYet


@dataclass(frozen=True)
class Decision:
    retrain: bool
    reason: str


def load_thresholds() -> dict[str, Any]:
    """Lit config/settings.yaml (monté dans le conteneur sur /config)."""
    import yaml  # installé avec Prefect

    path = Path(get_settings().settings_file)
    with path.open(encoding="utf-8") as file:
        return yaml.safe_load(file)


def should_retrain(kind: str, metrics: dict[str, float]) -> Decision:
    """kind : "forecast", "clusters", "rules" ou "deployed_model"."""
    raise NotImplementedYet("Règles de réentraînement", "lot 3")
