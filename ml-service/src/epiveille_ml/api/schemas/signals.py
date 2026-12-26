"""Schéma des signaux de veille renvoyés par l'API. (T18)"""

from datetime import date

from epiveille_ml.api.schemas.common import ApiModel


class SignalOut(ApiModel):
    """Un signal de veille classé (table ml.signals)."""

    first_seen: date
    published_on: date
    source: str
    kind: str
    title: str
    summary: str
    url: str
    region_code: str | None
    probability: float
    relevant: bool
    classifier: str
