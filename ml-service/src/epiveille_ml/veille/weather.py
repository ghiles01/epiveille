"""Météo par région : signaux de froid. (T18)

Source : API d'archives d'Open-Meteo (gratuite, sans clé, données disponibles jusqu'à la veille) :
    https://archive-api.open-meteo.com/v1/archive
Une seule requête interroge les 13 chefs-lieux de région (latitudes et longitudes séparées par des
virgules) ; la réponse est une liste JSON, dans le même ordre que les villes demandées.

Le froid favorise la circulation de la grippe (vie en intérieur, air sec). Pour chaque région, on
compare la température moyenne des 7 derniers jours connus à celle des 7 jours d'avant. Un signal
n'est créé que si la semaine est froide ou se refroidit nettement (seuils ci-dessous) : une
semaine ordinaire n'est pas un signal.

Les archives remontent jusqu'en 1940 : contrairement aux flux RSS, on peut rejouer une saison.
La fenêtre demandée s'arrête la veille de as_of, donc rien du futur n'est lu.
"""

from __future__ import annotations

import json
from datetime import date, timedelta
from typing import TYPE_CHECKING

from epiveille_ml.core.errors import DataValidationError
from epiveille_ml.data.regions import regions
from epiveille_ml.veille.signals import make_table

if TYPE_CHECKING:
    import pandas as pd

URL = "https://archive-api.open-meteo.com/v1/archive"
SOURCE = "meteo"

# Chef-lieu de chaque région : (ville, latitude, longitude).
REGION_TOWNS = {
    "11": ("Paris", 48.8566, 2.3522),
    "24": ("Orléans", 47.9030, 1.9093),
    "27": ("Dijon", 47.3220, 5.0415),
    "28": ("Rouen", 49.4432, 1.0999),
    "32": ("Lille", 50.6292, 3.0573),
    "44": ("Strasbourg", 48.5734, 7.7521),
    "52": ("Nantes", 47.2184, -1.5536),
    "53": ("Rennes", 48.1173, -1.6778),
    "75": ("Bordeaux", 44.8378, -0.5792),
    "76": ("Toulouse", 43.6047, 1.4442),
    "84": ("Lyon", 45.7640, 4.8357),
    "93": ("Marseille", 43.2965, 5.3698),
    "94": ("Ajaccio", 41.9192, 8.7386),
}

WINDOW_DAYS = 14  # deux semaines : la dernière et celle d'avant
COLD_MEAN_C = 3.0  # semaine froide : moyenne des 7 derniers jours à 3 °C ou moins
DROP_C = 4.0  # refroidissement net : baisse d'au moins 4 °C d'une semaine à l'autre
MIN_DAYS = 5  # il faut au moins 5 jours connus dans chaque semaine pour comparer


def window(as_of: date) -> tuple[date, date]:
    """Les 14 jours qui précèdent as_of (as_of exclu)."""
    end = as_of - timedelta(days=1)
    return end - timedelta(days=WINDOW_DAYS - 1), end


class WeatherCollector:
    """Les températures des 13 chefs-lieux, converties en signaux de froid."""

    source = SOURCE
    kind = "meteo"

    def download(self, as_of: date) -> bytes:
        import httpx

        start, end = window(as_of)
        towns = [REGION_TOWNS[code] for code in sorted(REGION_TOWNS)]
        response = httpx.get(
            URL,
            params={
                "latitude": ",".join(f"{lat}" for _, lat, _ in towns),
                "longitude": ",".join(f"{lon}" for _, _, lon in towns),
                "start_date": start.isoformat(),
                "end_date": end.isoformat(),
                "daily": "temperature_2m_mean,temperature_2m_min",
                "timezone": "Europe/Paris",
            },
            timeout=30,
        )
        response.raise_for_status()
        return response.content

    def parse(self, content: bytes, as_of: date) -> pd.DataFrame:
        return parse(content, as_of)

    def fetch(self, as_of: date) -> pd.DataFrame:
        return self.parse(self.download(as_of), as_of)


def parse(content: bytes, as_of: date) -> pd.DataFrame:
    """Convertit la réponse d'Open-Meteo en signaux de froid (format commun des signaux).

    La réponse doit contenir une entrée par région, dans l'ordre des codes de REGION_TOWNS.
    """
    try:
        answer = json.loads(content)
    except json.JSONDecodeError as error:
        raise DataValidationError(f"Réponse météo illisible : {error}") from error
    if isinstance(answer, dict):  # une seule ville demandée : pas de liste
        answer = [answer]
    codes = sorted(REGION_TOWNS)
    if len(answer) != len(codes):
        raise DataValidationError(
            f"Réponse météo : {len(answer)} villes reçues pour {len(codes)} régions."
        )

    rows = []
    for code, place in zip(codes, answer, strict=True):
        daily = place.get("daily") or {}
        if "time" not in daily or "temperature_2m_mean" not in daily:
            raise DataValidationError("Réponse météo sans températures journalières.")
        signal = _cold_signal(code, daily, as_of)
        if signal:
            rows.append(signal)
    return make_table(rows, as_of)


def _cold_signal(code: str, daily: dict, as_of: date) -> dict | None:
    """Le signal de froid d'une région, ou None si la semaine n'a rien de remarquable."""
    days = [
        (date.fromisoformat(day), mean)
        for day, mean in zip(daily["time"], daily["temperature_2m_mean"], strict=True)
        if mean is not None and date.fromisoformat(day) < as_of
    ]
    if not days:
        return None
    last_day = days[-1][0]
    last_week = [mean for day, mean in days if day > last_day - timedelta(days=7)]
    previous_week = [
        mean
        for day, mean in days
        if last_day - timedelta(days=14) < day <= last_day - timedelta(days=7)
    ]
    if len(last_week) < MIN_DAYS:
        return None

    mean_now = sum(last_week) / len(last_week)
    drop = None
    if len(previous_week) >= MIN_DAYS:
        drop = sum(previous_week) / len(previous_week) - mean_now

    cold = mean_now <= COLD_MEAN_C
    cooling = drop is not None and drop >= DROP_C
    if not (cold or cooling):
        return None

    region = regions()[code]
    town, latitude, longitude = REGION_TOWNS[code]
    first_day = last_day - timedelta(days=WINDOW_DAYS - 1)
    if cold and cooling:
        title = f"Vague de froid en {region}"
    elif cold:
        title = f"Froid marqué en {region}"
    else:
        title = f"Net refroidissement en {region}"
    summary = f"{town} : {_c(mean_now)} en moyenne sur les 7 derniers jours"
    if drop is not None:
        direction = "en baisse" if drop >= 0 else "en hausse"
        summary += f", {direction} de {_c(abs(drop))} par rapport à la semaine précédente"
    summary += "."
    return {
        "source": SOURCE,
        "kind": "meteo",
        "published_on": last_day,
        "title": title,
        "summary": summary,
        # Les données de la région pour ces 14 jours : une adresse par région et par semaine,
        # qui sert aussi à éviter les doublons.
        "url": (
            f"{URL}?latitude={latitude}&longitude={longitude}"
            f"&start_date={first_day.isoformat()}&end_date={last_day.isoformat()}"
            "&daily=temperature_2m_mean"
        ),
        "region_code": code,
    }


def _c(value: float) -> str:
    """12.345 donne « 12,3 °C » (écriture française)."""
    return f"{value:.1f}".replace(".", ",") + " °C"


__all__ = ["REGION_TOWNS", "URL", "WeatherCollector", "parse", "window"]
