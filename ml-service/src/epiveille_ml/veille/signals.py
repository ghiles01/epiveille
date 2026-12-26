"""Le format commun d'un signal de veille. (T18)

Un signal est une information extérieure qui pourrait annoncer ou expliquer une hausse de la
grippe : une actualité de Santé publique France, un article de presse, une vague de froid.
Chaque source est convertie dans la même table, une ligne par signal :

    source        d'où vient le signal (spf_actualites, franceinfo_sante, meteo…)
    kind          "actualite" ou "meteo"
    published_on  date de publication (date de collecte si la source n'en donne pas)
    title         titre court
    summary       texte sans HTML, au plus SUMMARY_MAX_CHARS caractères
    url           adresse de la page ; sert aussi à repérer les doublons
    region_code   code INSEE de la région citée, ou None si le signal est national

Le classifieur (T18, étape suivante) lit title + summary et décide si le signal est pertinent.
"""

from __future__ import annotations

import html
import re
import unicodedata
from datetime import date
from typing import TYPE_CHECKING

from epiveille_ml.data.regions import regions

if TYPE_CHECKING:
    import pandas as pd

SIGNAL_COLUMNS = ["source", "kind", "published_on", "title", "summary", "url", "region_code"]
SUMMARY_MAX_CHARS = 1000

_TAG = re.compile(r"<[^>]+>")
_SPACES = re.compile(r"\s+")


def clean_text(raw: str | None) -> str:
    """Retire les balises HTML et les entités, et ramène les espaces à un seul."""
    if not raw:
        return ""
    text = html.unescape(_TAG.sub(" ", raw))
    return _SPACES.sub(" ", text).strip()


def _fold(text: str) -> str:
    """Minuscules, sans accents ni tirets : « Île-de-France » donne « ile de france »."""
    text = unicodedata.normalize("NFKD", text)
    text = "".join(char for char in text if not unicodedata.combining(char))
    return _SPACES.sub(" ", re.sub(r"[-'’]", " ", text.lower()))


def detect_region(text: str) -> str | None:
    """Le code de la région citée dans le texte, ou None si aucune (ou plusieurs) n'est citée.

    Le nom officiel suffit (reference/regions.csv), sans tenir compte des accents ni des tirets.
    Un texte qui cite plusieurs régions est considéré comme national.
    """
    folded = f" {_fold(text)} "
    found = {code for code, name in regions().items() if f" {_fold(name)} " in folded}
    return found.pop() if len(found) == 1 else None


def empty_table() -> pd.DataFrame:
    import pandas as pd

    return pd.DataFrame(columns=SIGNAL_COLUMNS)


def make_table(rows: list[dict], as_of: date) -> pd.DataFrame:
    """Range les signaux au format commun, sans doublon d'adresse ni signal postérieur à as_of."""
    import pandas as pd

    if not rows:
        return empty_table()
    table = pd.DataFrame(rows)
    for column in SIGNAL_COLUMNS:
        if column not in table.columns:
            table[column] = None
    table["summary"] = table["summary"].fillna("").str.slice(0, SUMMARY_MAX_CHARS)
    table = table[(table["title"].str.len() > 0) & (table["url"].str.len() > 0)]
    table = table[table["published_on"] <= as_of]
    table = table.drop_duplicates(subset="url", keep="first")
    table = table.sort_values(["published_on", "source", "title"], ascending=[False, True, True])
    return table.reset_index(drop=True)[SIGNAL_COLUMNS]


__all__ = ["SIGNAL_COLUMNS", "clean_text", "detect_region", "empty_table", "make_table"]
