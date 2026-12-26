"""Flux RSS : actualités de Santé publique France et presse santé. (T18)

Flux vérifiés en décembre 2026 (RSS 2.0, une balise <item> par article) :
    - Santé publique France publie ses flux sur https://www.santepubliquefrance.fr/rss.
      Ses <pubDate> sont vides : la date retenue est alors celle de la collecte (as_of).
    - franceinfo, rubrique santé.
    - Google Actualités, recherche « grippe » en français (usage non commercial).

Un flux RSS ne contient que les derniers articles : on ne peut pas y relire le passé. Pour
rejouer une saison, on relit donc les signaux déjà enregistrés dans la base, pas le flux.
"""

from __future__ import annotations

import logging
import xml.etree.ElementTree as ET
from datetime import date
from email.utils import parsedate_to_datetime
from typing import TYPE_CHECKING

from epiveille_ml.core.errors import DataValidationError
from epiveille_ml.veille.signals import clean_text, detect_region, make_table

if TYPE_CHECKING:
    import pandas as pd

log = logging.getLogger(__name__)

FEEDS = {
    "spf_actualites": "https://www.santepubliquefrance.fr/rss/actualites.xml",
    "spf_communiques": "https://www.santepubliquefrance.fr/rss/communiques-de-presse.xml",
    "franceinfo_sante": "https://www.francetvinfo.fr/sante.rss",
    "google_actualites_grippe": (
        "https://news.google.com/rss/search?q=grippe+OR+%C3%A9pid%C3%A9mie&hl=fr&gl=FR&ceid=FR:fr"
    ),
}


class RssCollector:
    """Un flux RSS : sait le télécharger et le convertir au format commun des signaux."""

    kind = "actualite"

    def __init__(self, source: str) -> None:
        if source not in FEEDS:
            raise DataValidationError(f"Flux RSS inconnu : {source}")
        self.source = source

    def download(self, as_of: date) -> bytes:
        """Le flux brut, tel que publié aujourd'hui (as_of est accepté pour avoir la même
        signature que la météo ; un flux RSS ne permet pas de remonter dans le temps)."""
        import httpx

        response = httpx.get(
            FEEDS[self.source],
            follow_redirects=True,
            timeout=30,
            headers={"User-Agent": "EpiVeille/1.0 (projet universitaire)"},
        )
        response.raise_for_status()
        return response.content

    def parse(self, content: bytes, as_of: date) -> pd.DataFrame:
        return parse(content, self.source, as_of)

    def fetch(self, as_of: date) -> pd.DataFrame:
        return self.parse(self.download(as_of), as_of)


def parse(content: bytes, source: str, as_of: date) -> pd.DataFrame:
    """Convertit un flux RSS 2.0 au format commun des signaux (veille/signals.py).

    Séparée du téléchargement : elle se teste sans Internet. Un article daté après as_of est
    retiré ; un article sans date reçoit la date as_of.
    """
    try:
        root = ET.fromstring(content)
    except ET.ParseError as error:
        raise DataValidationError(f"Flux {source} illisible : {error}") from error

    items = root.findall("./channel/item")
    if root.tag != "rss" or not root.findall("./channel"):
        raise DataValidationError(f"Flux {source} : ce n'est pas un flux RSS 2.0.")

    rows = []
    for item in items:
        title = clean_text(item.findtext("title"))
        summary = clean_text(item.findtext("description"))
        rows.append(
            {
                "source": source,
                "kind": "actualite",
                "published_on": _published_on(item.findtext("pubDate"), as_of),
                "title": title,
                "summary": summary,
                "url": (item.findtext("link") or "").strip(),
                "region_code": detect_region(f"{title} {summary}"),
            }
        )
    return make_table(rows, as_of)


def _published_on(raw: str | None, as_of: date) -> date:
    """La date de <pubDate> (format RFC 822), ou as_of si elle est vide ou illisible."""
    if not raw or not raw.strip():
        return as_of
    try:
        return parsedate_to_datetime(raw.strip()).date()
    except (TypeError, ValueError):
        log.warning("Date RSS illisible, remplacée par %s : %r", as_of, raw)
        return as_of


__all__ = ["FEEDS", "RssCollector", "parse"]
