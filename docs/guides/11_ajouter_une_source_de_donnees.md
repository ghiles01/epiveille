# 11 · Ajouter une source de données

Une source de données externe (Sentinelles, Odissé, météo…) est lue par un **connecteur** : une
classe de `ml-service/src/epiveille_ml/data/connectors/`, qui télécharge les données et les
convertit au format commun. Les deux sources principales ont déjà leur fichier : `sentinelles.py`
et `odisse.py`.

Ce que contiennent les sources et le format commun attendu : `docs/data_dictionary.md`,
sections 1 et 2.

## 1. La forme d'un connecteur

Il hérite de `BaseConnector` (`connectors/base.py`) et code une seule méthode :

```python
def fetch(self, as_of: date) -> pd.DataFrame:
    """Les données telles qu'elles étaient connues le jour as_of, au format commun :
    region_code, week (AAAA-Sxx), indicator, age_group, value.
    """
```

`as_of` est la date du jour **pour la plateforme** (`clock.today()`). En fonctionnement normal,
c'est aujourd'hui. Pendant le rejeu d'une saison passée, c'est une date ancienne : le connecteur ne
doit alors renvoyer **aucune semaine postérieure** à `as_of`. Sinon le modèle « verrait le futur » et
ses résultats seraient faussement bons.

## 2. Exemple : Sentinelles

Version simplifiée du vrai connecteur (`data/connectors/sentinelles.py`, codé et testé).

```python
from __future__ import annotations

import io
from datetime import date
from typing import TYPE_CHECKING

import httpx

from epiveille_ml.core.errors import DataValidationError
from epiveille_ml.data.connectors.base import BaseConnector

if TYPE_CHECKING:
    import pandas as pd

URL = "https://www.sentiweb.fr/datasets/all/inc-{indicator}-RDD.csv"
INDICATORS = {"syndrome_grippal": 3, "diarrhee_aigue": 6}


class SentinellesConnector(BaseConnector):
    source = "sentinelles"

    def fetch(self, as_of: date) -> pd.DataFrame:
        response = httpx.get(URL.format(indicator=INDICATORS["syndrome_grippal"]), timeout=60)
        response.raise_for_status()
        return parse(response.content, as_of)


def parse(content: bytes, as_of: date) -> pd.DataFrame:
    """Séparée de fetch : elle se teste sans Internet, sur un petit fichier d'exemple."""
    import pandas as pd

    raw = pd.read_csv(io.BytesIO(content), encoding="iso-8859-1", comment="#")
    missing = {"week", "geo_insee", "inc100"} - set(raw.columns)
    if missing:
        raise DataValidationError(f"Colonnes absentes du fichier Sentinelles : {sorted(missing)}")

    year, week = raw["week"] // 100, raw["week"] % 100
    table = pd.DataFrame({
        "region_code": raw["geo_insee"].astype(str),
        "week": year.astype(str) + "-S" + week.astype(str).str.zfill(2),
        "indicator": "sentinelles_inc100",
        "age_group": "tous",
        "value": raw["inc100"].astype(float),
    })
    return table[table["week"] <= iso_week(as_of)]


def iso_week(day: date) -> str:
    year, week, _ = day.isocalendar()
    return f"{year}-S{week:02d}"
```

Points d'attention (détails dans le dictionnaire des données) :

- **Vérifiez l'adresse et les colonnes** sur le site de la source : elles changent parfois.
  Sentinelles propose aussi une API documentée : https://www.sentiweb.fr/api/v1/datasets/rest
  Le connecteur vérifie les colonnes et lève une erreur claire si l'une manque.
- Sentinelles : fichier en ISO-8859-1, semaine écrite `202346`, taux pour 100 000 dans `inc100`.
- Odissé : utiliser le jeu **régional** (`grippe-passages-urgences-et-actes-sos-medecin_reg`), par
  l'API `exports/csv` (adresse dans `odisse.py`). Les taux départementaux ne s'additionnent pas.
- Comparer des semaines écrites `AAAA-Sxx` fonctionne tant que le numéro a deux chiffres (`S05`).
- Les codes de région doivent être ceux de `reference/regions.csv` (régions de 2016).

## 3. Conserver chaque collecte

Les valeurs récentes sont corrigées par les sources pendant quelques semaines. Pour savoir ce qui
était connu à chaque date, **chaque collecte est gardée telle quelle, sans écraser la précédente**
(un instantané) :

1. le fichier brut téléchargé est rangé avec `storage/files.py` ;
2. une ligne est ajoutée dans `ml.snapshots` (date, source, fichier) ;
3. les valeurs au format commun vont dans `ml.observations`, liées à leur instantané.

Les tables sont à créer (guide 10). Pour `as_of` dans le passé, on relit l'instantané le plus récent
**antérieur** à cette date au lieu de télécharger.

## 4. Brancher le connecteur

- Collecte chaque semaine : étape 1 du flow `weekly-cycle` (`flows/weekly.py`).
- Chargement de tout l'historique au premier démarrage : flow `backfill` (`flows/backfill.py`).

Voir le guide 12 pour les flows.

## 5. Tester sans Internet

Les tests ne doivent pas dépendre du site de la source (lent, parfois en panne). Rangez un extrait
de quelques lignes du vrai fichier dans `ml-service/tests/data/`, et testez `parse` :

```python
from datetime import date
from pathlib import Path

from epiveille_ml.data.connectors.sentinelles import parse

SAMPLE = Path(__file__).parent / "data" / "sentinelles_extrait.csv"


def test_parse_converts_to_the_common_format():
    table = parse(SAMPLE.read_bytes(), as_of=date(2024, 1, 15))
    assert list(table.columns) == ["region_code", "week", "indicator", "age_group", "value"]
    assert table["week"].max() <= "2024-S03"  # rien après as_of
```

L'appel réel au site se vérifie à la main :

```
docker compose exec ml-service python -c "from datetime import date; from epiveille_ml.data.connectors.sentinelles import SentinellesConnector; print(SentinellesConnector().fetch(date.today()).tail())"
```
