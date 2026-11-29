"""Connecteur Sentinelles (data/connectors/sentinelles.py), testé sans Internet.

tests/data/sentinelles_extrait.csv : début du vrai fichier (novembre 2026), plus quelques
lignes ajoutées à la main pour les cas particuliers.
"""

from datetime import date
from pathlib import Path

import pytest

from epiveille_ml.core.errors import DataValidationError
from epiveille_ml.data.connectors import sentinelles
from epiveille_ml.data.connectors.sentinelles import SentinellesConnector, iso_week, parse

SAMPLE = (Path(__file__).parent / "data" / "sentinelles_extrait.csv").read_bytes()


def test_converts_to_the_common_format():
    table = parse(SAMPLE, as_of=date(2026, 11, 29))

    assert list(table.columns) == ["region_code", "week", "indicator", "age_group", "value"]
    assert set(table["indicator"]) == {"sentinelles_inc100"}
    assert set(table["age_group"]) == {"tous"}
    grand_est = table[(table["region_code"] == "44") & (table["week"] == "2026-S47")]
    assert grand_est["value"].tolist() == [120.0]  # inc100 : taux pour 100 000 habitants


def test_weeks_are_written_with_two_digits():
    weeks = set(parse(SAMPLE, as_of=date(2026, 11, 29))["week"])
    assert {"2025-S52", "2026-S01", "2026-S46", "2026-S47"} == weeks


def test_rows_without_rate_are_dropped():
    table = parse(SAMPLE, as_of=date(2026, 11, 29))
    assert "94" not in set(table["region_code"])
    assert table["value"].notna().all()


def test_nothing_after_as_of():
    # Le 15 novembre 2026 tombe en semaine 46 : la semaine 47 n'était pas encore connue.
    table = parse(SAMPLE, as_of=date(2026, 11, 15))
    assert table["week"].max() == "2026-S46"
    assert len(parse(SAMPLE, as_of=date(2025, 12, 1))) == 0


def test_missing_column_is_explained():
    content = b"week,indicator,inc\n202647,3,6805\n"
    with pytest.raises(DataValidationError, match="geo_insee, inc100"):
        parse(content, as_of=date(2026, 11, 29))


@pytest.mark.parametrize(
    ("day", "expected"),
    [
        (date(2026, 11, 29), "2026-S48"),
        (date(2026, 1, 1), "2026-S01"),
        (date(2021, 1, 3), "2020-S53"),  # le 3 janvier 2021 appartient à la dernière semaine 2020
    ],
)
def test_iso_week(day, expected):
    assert iso_week(day) == expected


def test_fetch_uses_the_download(monkeypatch):
    monkeypatch.setattr(SentinellesConnector, "download", lambda self: SAMPLE)
    table = SentinellesConnector().fetch(date(2026, 11, 29))
    assert len(table) == 8


def test_unknown_indicator_is_refused():
    with pytest.raises(DataValidationError, match="varicelle"):
        SentinellesConnector("varicelle")


def test_download_address():
    assert sentinelles.URL.format(indicator=3).endswith("/datasets/all/inc-3-RDD.csv")
