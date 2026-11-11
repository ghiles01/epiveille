"""Prévient le backend qu'un événement a eu lieu (fin d'un flow, alerte possible…).

Le backend reçoit POST /internal/events, protégé par INTERNAL_API_TOKEN.
"""

from __future__ import annotations

import logging
from typing import Any

from epiveille_ml.core.config import get_settings

log = logging.getLogger(__name__)


def notify_backend(event: str, payload: dict[str, Any] | None = None) -> bool:
    """Envoie l'événement. Renvoie False si le backend ne répond pas (sans planter le flow)."""
    import httpx  # installé avec Prefect

    settings = get_settings()
    try:
        response = httpx.post(
            f"{settings.backend_url}/internal/events",
            json={"event": event, "payload": payload or {}},
            headers={"X-Internal-Token": settings.internal_api_token},
            timeout=10,
        )
        response.raise_for_status()
    except httpx.HTTPError as error:
        log.warning("Événement %s non transmis au backend : %s", event, error)
        return False
    return True
