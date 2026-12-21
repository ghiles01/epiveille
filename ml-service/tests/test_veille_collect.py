"""Collecte des signaux de veille (veille/), testée sans Internet. (T18)

tests/data/veille_spf_extrait.xml : début du vrai flux de Santé publique France (décembre 2026),
plus un article ajouté à la main. tests/data/veille_presse_extrait.xml : flux de presse réduit,
avec les cas particuliers (article futur, date illisible, doublon).
"""

import json
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import pytest

from epiveille_ml.core.errors import DataValidationError
from epiveille_ml.veille import rss, weather
from epiveille_ml.veille.collect import collect_signals, default_collectors
from epiveille_ml.veille.signals import SIGNAL_COLUMNS, clean_text, detect_region, make_table

DATA = Path(__file__).parent / "data"
SPF = (DATA / "veille_spf_extrait.xml").read_bytes()
PRESSE = (DATA / "veille_presse_extrait.xml").read_bytes()
AS_OF = date(2026, 12, 21)


# --- Format commun -----------------------------------------------------------------------


def test_clean_text_removes_html_and_entities():
    assert clean_text("<p><span>Grippe&nbsp;:  hausse</span></p>") == "Grippe : hausse"
    assert clean_text(None) == ""


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Hausse de la grippe en Ile de France", "11"),  # sans accent ni tiret
        ("Les urgences de PROVENCE-ALPES-CÔTE D’AZUR saturées", "93"),
        ("Épidémie en Bretagne et en Normandie", None),  # deux régions : national
        ("La grippe progresse dans tout le pays", None),
        ("Le Grand Est touché", "44"),
    ],
)
def test_detect_region(text, expected):
    assert detect_region(text) == expected


def test_make_table_on_no_rows_gives_the_common_columns():
    assert list(make_table([], AS_OF).columns) == SIGNAL_COLUMNS


# --- Flux RSS ----------------------------------------------------------------------------


def test_spf_feed_is_converted_to_the_common_format():
    table = rss.parse(SPF, "spf_actualites", AS_OF)

    assert list(table.columns) == SIGNAL_COLUMNS
    assert len(table) == 3
    assert set(table["source"]) == {"spf_actualites"}
    assert set(table["kind"]) == {"actualite"}
    # Les <pubDate> de Santé publique France sont vides : date de collecte.
    assert set(table["published_on"]) == {AS_OF}
    assert not table["summary"].str.contains("<").any()  # HTML retiré


def test_spf_region_is_detected():
    table = rss.parse(SPF, "spf_actualites", AS_OF)
    bretagne = table[table["title"].str.contains("Bretagne")]
    assert bretagne["region_code"].tolist() == ["53"]


def test_press_feed_keeps_nothing_after_as_of_and_no_duplicate():
    table = rss.parse(PRESSE, "franceinfo_sante", AS_OF)

    assert (table["published_on"] <= AS_OF).all()
    assert "https://www.franceinfo.fr/sante/futur.html" not in set(table["url"])
    assert table["url"].is_unique
    assert len(table) == 3


def test_press_feed_dates():
    table = rss.parse(PRESSE, "franceinfo_sante", AS_OF).set_index("url")
    base = "https://www.franceinfo.fr/sante/"
    assert table.loc[base + "migraine-traitement.html", "published_on"] == date(2026, 12, 19)
    assert table.loc[base + "date-illisible.html", "published_on"] == AS_OF
    assert table.loc[base + "grippe-urgences-ile-de-france.html", "region_code"] == "11"


def test_unreadable_feed_raises_a_clear_error():
    with pytest.raises(DataValidationError, match="illisible"):
        rss.parse(b"<html><body>Erreur 500", "spf_actualites", AS_OF)
    with pytest.raises(DataValidationError, match="RSS 2.0"):
        rss.parse(b"<feed></feed>", "spf_actualites", AS_OF)


def test_unknown_feed_is_refused():
    with pytest.raises(DataValidationError, match="inconnu"):
        rss.RssCollector("inconnu")


# --- Météo -------------------------------------------------------------------------------


def _weather_answer(as_of: date, means_by_code: dict[str, list[float | None]]) -> bytes:
    """Une fausse réponse d'Open-Meteo : 14 jours par région, 10 °C stables par défaut."""
    start, _ = weather.window(as_of)
    days = [(start + timedelta(days=i)).isoformat() for i in range(weather.WINDOW_DAYS)]
    answer = []
    for code in sorted(weather.REGION_TOWNS):
        means = means_by_code.get(code, [10.0] * weather.WINDOW_DAYS)
        answer.append({"daily": {"time": days, "temperature_2m_mean": means}})
    return json.dumps(answer).encode()


def test_window_stops_the_day_before_as_of():
    start, end = weather.window(AS_OF)
    assert end == date(2026, 12, 20)
    assert (end - start).days == weather.WINDOW_DAYS - 1


def test_ordinary_week_gives_no_signal():
    assert weather.parse(_weather_answer(AS_OF, {}), AS_OF).empty


def test_cold_week_gives_a_regional_signal():
    cold = [4.0] * 7 + [-1.0] * 7  # 7 jours à 4 °C puis 7 jours à -1 °C
    table = weather.parse(_weather_answer(AS_OF, {"44": cold}), AS_OF)

    assert len(table) == 1
    signal = table.iloc[0]
    assert signal["region_code"] == "44"
    assert signal["kind"] == "meteo"
    assert signal["title"] == "Vague de froid en Grand Est"  # froid et refroidissement
    assert "Strasbourg : -1,0 °C" in signal["summary"]
    assert "en baisse de 5,0 °C" in signal["summary"]
    assert signal["published_on"] == date(2026, 12, 20)


def test_sharp_cooling_without_cold_gives_a_signal():
    cooling = [14.0] * 7 + [8.0] * 7
    table = weather.parse(_weather_answer(AS_OF, {"75": cooling}), AS_OF)
    assert table["title"].tolist() == ["Net refroidissement en Nouvelle-Aquitaine"]


def test_missing_last_days_are_ignored():
    # Les archives n'ont pas toujours la veille : les jours vides sont ignorés.
    cold = [1.0] * 12 + [None, None]
    table = weather.parse(_weather_answer(AS_OF, {"11": cold}), AS_OF)
    assert table["published_on"].tolist() == [date(2026, 12, 18)]
    assert table["title"].tolist() == ["Froid marqué en Île-de-France"]


def test_weather_answer_with_missing_regions_is_refused():
    with pytest.raises(DataValidationError, match="villes reçues"):
        weather.parse(json.dumps([{"daily": {}}]).encode(), AS_OF)


# --- Collecte de toutes les sources ------------------------------------------------------


class FakeCollector:
    def __init__(self, source: str, table: pd.DataFrame | None = None, error=None):
        self.source, self.table, self.error = source, table, error

    def fetch(self, as_of: date) -> pd.DataFrame:
        if self.error:
            raise self.error
        return self.table


def test_default_collectors_cover_every_source():
    sources = [collector.source for collector in default_collectors()]
    assert sources == [*rss.FEEDS, "meteo"]


def test_collect_signals_merges_sources_and_survives_a_failure():
    spf = rss.parse(SPF, "spf_actualites", AS_OF)
    presse = rss.parse(PRESSE, "franceinfo_sante", AS_OF)
    collectors = [
        FakeCollector("spf_actualites", spf),
        FakeCollector("franceinfo_sante", presse),
        FakeCollector("meteo", error=ConnectionError("réseau coupé")),
    ]

    result = collect_signals(AS_OF, collectors)

    assert len(result.signals) == len(spf) + len(presse)
    assert result.counts == {"spf_actualites": 3, "franceinfo_sante": 3}
    assert result.errors == {"meteo": "réseau coupé"}
    assert list(result.signals.columns) == SIGNAL_COLUMNS


def test_collect_signals_with_every_source_down_gives_an_empty_table():
    result = collect_signals(AS_OF, [FakeCollector("meteo", error=TimeoutError())])
    assert result.signals.empty
    assert result.errors == {"meteo": "TimeoutError"}
