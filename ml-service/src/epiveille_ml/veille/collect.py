"""Collecte des signaux de veille de toutes les sources. (T18)

Une source en panne ne bloque pas les autres : son erreur est notée dans le résultat et la
collecte continue. Le classement (pertinent ou non) et l'enregistrement en base viennent après,
dans le cycle de la semaine.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import date
from typing import TYPE_CHECKING, Protocol

from epiveille_ml.core import clock
from epiveille_ml.veille.rss import FEEDS, RssCollector
from epiveille_ml.veille.signals import SIGNAL_COLUMNS, empty_table
from epiveille_ml.veille.weather import WeatherCollector

if TYPE_CHECKING:
    import pandas as pd

log = logging.getLogger(__name__)


class Collector(Protocol):
    source: str

    def fetch(self, as_of: date) -> pd.DataFrame: ...


def default_collectors() -> list[Collector]:
    """Toutes les sources de veille : les flux RSS puis la météo."""
    return [*(RssCollector(source) for source in FEEDS), WeatherCollector()]


@dataclass
class VeilleCollectResult:
    as_of: date
    signals: pd.DataFrame
    counts: dict[str, int] = field(default_factory=dict)  # source -> nombre de signaux
    errors: dict[str, str] = field(default_factory=dict)  # source -> message d'erreur


def collect_signals(
    as_of: date | None = None, collectors: list[Collector] | None = None
) -> VeilleCollectResult:
    """Les signaux de toutes les sources, connus à as_of (par défaut clock.today()).

    collectors : pour les tests (faux collecteurs sans réseau) ; par défaut toutes les sources.
    """
    import pandas as pd

    as_of = as_of or clock.today()
    collectors = default_collectors() if collectors is None else collectors

    tables, counts, errors = [], {}, {}
    for collector in collectors:
        try:
            table = collector.fetch(as_of)
        except Exception as error:  # une source en panne ne bloque pas les autres
            log.warning("Veille : source %s en échec : %s", collector.source, error)
            errors[collector.source] = str(error) or type(error).__name__
            continue
        counts[collector.source] = len(table)
        tables.append(table)

    tables = [table for table in tables if not table.empty]
    if tables:
        signals = pd.concat(tables, ignore_index=True)[SIGNAL_COLUMNS]
        signals = signals.drop_duplicates(subset="url", keep="first").reset_index(drop=True)
    else:
        signals = empty_table()
    log.info("Veille au %s : %s signaux, %s source(s) en échec.", as_of, len(signals), len(errors))
    return VeilleCollectResult(as_of=as_of, signals=signals, counts=counts, errors=errors)


__all__ = ["Collector", "VeilleCollectResult", "collect_signals", "default_collectors"]
