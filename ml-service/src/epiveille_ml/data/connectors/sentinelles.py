"""Réseau Sentinelles : incidence hebdomadaire vue en médecine générale. (Lot 1)

Site : https://www.sentiweb.fr (rubrique Données).
Fichier régional (régions de 2016), tout l'historique depuis fin 1984, environ 1,3 Mo :
    https://www.sentiweb.fr/datasets/all/inc-<indicateur>-RDD.csv

Format du fichier (vérifié en novembre 2026) :
    - encodage ISO-8859-1 ;
    - première ligne : un commentaire qui commence par « # » (source et métadonnées) ;
    - colonnes : week, indicator, inc, inc_low, inc_up, inc100, inc100_low, inc100_up,
      geo_insee, geo_name ;
    - week : année × 100 + semaine ISO, par exemple 202647.
"""

from __future__ import annotations

import io
from datetime import date
from typing import TYPE_CHECKING

from epiveille_ml.core.errors import DataValidationError
from epiveille_ml.data.connectors.base import BaseConnector

if TYPE_CHECKING:
    import pandas as pd

URL = "https://www.sentiweb.fr/datasets/all/inc-{indicator}-RDD.csv"

# Numéros d'indicateur du réseau Sentinelles.
INDICATORS = {
    "syndrome_grippal": 3,
    "diarrhee_aigue": 6,
}

REQUIRED_COLUMNS = {"week", "inc100", "geo_insee"}
COMMON_COLUMNS = ["region_code", "week", "indicator", "age_group", "value"]


class SentinellesConnector(BaseConnector):
    source = "sentinelles"

    def __init__(self, indicator: str = "syndrome_grippal") -> None:
        if indicator not in INDICATORS:
            raise DataValidationError(f"Indicateur Sentinelles inconnu : {indicator}")
        self.indicator = indicator

    def fetch(self, as_of: date) -> pd.DataFrame:
        """Télécharge le fichier et le convertit au format commun, jusqu'à la semaine de as_of."""
        return parse(self.download(), as_of)

    def download(self) -> bytes:
        """Le fichier brut, tel que publié. À conserver dans l'instantané de la collecte."""
        import httpx

        response = httpx.get(
            URL.format(indicator=INDICATORS[self.indicator]),
            follow_redirects=True,
            timeout=60,
        )
        response.raise_for_status()
        return response.content


def parse(content: bytes, as_of: date) -> pd.DataFrame:
    """Convertit le fichier Sentinelles au format commun (docs/data_dictionary.md, section 2).

    Séparée de fetch : elle se teste sans Internet, sur un petit fichier d'exemple.
    Les lignes sans taux sont retirées. Les semaines postérieures à as_of aussi : la
    plateforme ne doit jamais voir de données qu'elle n'aurait pas eues à cette date.
    """
    import pandas as pd

    raw = pd.read_csv(io.BytesIO(content), encoding="iso-8859-1", comment="#", dtype=str)
    missing = REQUIRED_COLUMNS - set(raw.columns)
    if missing:
        raise DataValidationError(
            f"Colonnes absentes du fichier Sentinelles : {', '.join(sorted(missing))}"
        )

    weeks = pd.to_numeric(raw["week"], errors="coerce")
    values = pd.to_numeric(raw["inc100"], errors="coerce")
    keep = weeks.notna() & values.notna() & raw["geo_insee"].notna()
    weeks, values, regions = weeks[keep].astype(int), values[keep], raw.loc[keep, "geo_insee"]

    table = pd.DataFrame(
        {
            "region_code": regions.str.strip(),
            "week": (weeks // 100).astype(str) + "-S" + (weeks % 100).astype(str).str.zfill(2),
            "indicator": "sentinelles_inc100",
            "age_group": "tous",
            "value": values.astype(float),
        }
    )
    table = table[table["week"] <= iso_week(as_of)]
    return table.sort_values(["week", "region_code"]).reset_index(drop=True)[COMMON_COLUMNS]


def iso_week(day: date) -> str:
    """La semaine ISO d'une date, au format commun : 2026-11-29 donne "2026-S48"."""
    year, week, _ = day.isocalendar()
    return f"{year}-S{week:02d}"
