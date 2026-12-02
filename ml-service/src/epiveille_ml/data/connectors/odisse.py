"""Odissé (Santé publique France) : urgences et SOS Médecins pour grippe. (Lot 1)

Jeu régional « grippe-passages-urgences-et-actes-sos-medecin_reg », environ 33 000 lignes :
    https://odisse.santepubliquefrance.fr/explore/dataset/grippe-passages-urgences-et-actes-sos-medecin_reg

Format de l'export CSV (vérifié en décembre 2026) :
    - UTF-8 avec BOM, séparateur « ; » ;
    - une ligne par semaine, région et classe d'âge ;
    - colonnes : date_complet (lundi de la semaine), semaine (« 2026-S47 »), reglib (nom),
      sursaud_cl_age_gene (classe d'âge), taux_passages_grippe_sau, taux_hospit_grippe_sau,
      taux_actes_grippe_sos, region (code INSEE, outre-mer compris) ;
    - un taux vide signifie « pas de donnée » (par exemple pas de SOS Médecins dans la région).

On utilise le jeu régional : Santé publique France précise que les taux départementaux ne
s'additionnent pas et ne se moyennent pas.
"""

from __future__ import annotations

import io
from datetime import date
from typing import TYPE_CHECKING

from epiveille_ml.core.errors import DataValidationError
from epiveille_ml.data.connectors.base import (
    COMMON_COLUMNS,
    METROPOLE_REGIONS,
    BaseConnector,
    iso_week,
)

if TYPE_CHECKING:
    import pandas as pd

API_URL = "https://odisse.santepubliquefrance.fr/api/explore/v2.1/catalog/datasets"
DATASETS = {
    "grippe_region": "grippe-passages-urgences-et-actes-sos-medecin_reg",
}

# Colonne du fichier -> code d'indicateur de la plateforme (docs/data_dictionary.md).
INDICATORS = {
    "taux_passages_grippe_sau": "urgences_taux",
    "taux_hospit_grippe_sau": "hospit_taux",
    "taux_actes_grippe_sos": "sos_taux",
}

# Classe d'âge du fichier -> classe d'âge de la plateforme.
AGE_GROUPS = {
    "Tous âges": "tous",
    "00-04 ans": "0-4",
    "05-14 ans": "5-14",
    "15-64 ans": "15-64",
    "65 ans ou plus": "65+",
}

REQUIRED_COLUMNS = {"semaine", "region", "sursaud_cl_age_gene", *INDICATORS}


class OdisseConnector(BaseConnector):
    source = "odisse"

    def __init__(self, dataset: str = "grippe_region") -> None:
        if dataset not in DATASETS:
            raise DataValidationError(f"Jeu Odissé inconnu : {dataset}")
        self.dataset = dataset

    def fetch(self, as_of: date) -> pd.DataFrame:
        """Télécharge le jeu et le convertit au format commun, jusqu'à la semaine de as_of."""
        return parse(self.download(), as_of)

    def download(self) -> bytes:
        """Le fichier brut (export CSV complet), tel que publié."""
        import httpx

        response = httpx.get(
            f"{API_URL}/{DATASETS[self.dataset]}/exports/csv",
            params={"delimiter": ";"},
            follow_redirects=True,
            timeout=180,
        )
        response.raise_for_status()
        return response.content


def parse(content: bytes, as_of: date) -> pd.DataFrame:
    """Convertit l'export Odissé au format commun (docs/data_dictionary.md, section 2).

    Une ligne du fichier (3 taux) donne jusqu'à 3 observations. Sont retirés : les régions
    d'outre-mer, les classes d'âge inconnues, les taux vides et les semaines après as_of.
    """
    import pandas as pd

    raw = pd.read_csv(io.BytesIO(content), sep=";", encoding="utf-8-sig", dtype=str)
    missing = REQUIRED_COLUMNS - set(raw.columns)
    if missing:
        raise DataValidationError(
            f"Colonnes absentes du fichier Odissé : {', '.join(sorted(missing))}"
        )

    raw["region"] = raw["region"].str.strip().str.zfill(2)
    raw["age_group"] = raw["sursaud_cl_age_gene"].str.strip().map(AGE_GROUPS)
    raw["semaine"] = raw["semaine"].str.strip()
    raw = raw[raw["region"].isin(METROPOLE_REGIONS) & raw["age_group"].notna()]
    raw = raw[raw["semaine"].str.fullmatch(r"\d{4}-S\d{2}", na=False)]

    long = raw.melt(
        id_vars=["region", "semaine", "age_group"],
        value_vars=list(INDICATORS),
        var_name="column",
        value_name="value",
    )
    long["value"] = pd.to_numeric(long["value"], errors="coerce")
    long = long[long["value"].notna()]

    table = pd.DataFrame(
        {
            "region_code": long["region"],
            "week": long["semaine"],
            "indicator": long["column"].map(INDICATORS),
            "age_group": long["age_group"],
            "value": long["value"].astype(float),
        }
    )
    table = table[table["week"] <= iso_week(as_of)]
    # Une même valeur publiée deux fois ne doit compter qu'une fois.
    table = table.drop_duplicates(
        subset=["region_code", "week", "indicator", "age_group"], keep="last"
    )
    return table.sort_values(["week", "region_code", "indicator", "age_group"]).reset_index(
        drop=True
    )[COMMON_COLUMNS]
