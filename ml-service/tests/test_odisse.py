"""Connecteur Odissé (data/connectors/odisse.py), testé sans Internet.

tests/data/odisse_extrait.csv : début du vrai export (décembre 2026, outre-mer compris),
plus quelques lignes ajoutées à la main pour les cas particuliers.
"""

from datetime import date
from pathlib import Path

import pytest

from epiveille_ml.core.errors import DataValidationError
from epiveille_ml.data.connectors.odisse import OdisseConnector, parse

SAMPLE = (Path(__file__).parent / "data" / "odisse_extrait.csv").read_bytes()
TODAY = date(2026, 12, 2)


def test_converts_to_the_common_format():
    table = parse(SAMPLE, as_of=TODAY)
    assert list(table.columns) == ["region_code", "week", "indicator", "age_group", "value"]
    idf = table[(table["region_code"] == "11") & (table["week"] == "2026-S47")]
    assert dict(zip(idf["indicator"], idf["value"], strict=True)) == pytest.approx(
        {"urgences_taux": 1015.0812065, "hospit_taux": 422.62024552, "sos_taux": 7550.1009787}
    )
    assert set(idf["age_group"]) == {"15-64"}


def test_only_metropolitan_regions():
    regions = set(parse(SAMPLE, as_of=TODAY)["region_code"])
    assert regions == {"11", "84", "94"}  # Guadeloupe, Martinique, Guyane, Mayotte retirées


def test_age_groups_are_renamed_and_unknown_ones_dropped():
    groups = set(parse(SAMPLE, as_of=TODAY)["age_group"])
    assert groups == {"tous", "0-4", "15-64", "65+"}


def test_empty_rates_are_dropped():
    corse = parse(SAMPLE, as_of=TODAY).query("region_code == '94'")
    assert corse["indicator"].tolist() == ["urgences_taux"]  # pas d'hospitalisation ni de SOS


def test_nothing_after_as_of():
    table = parse(SAMPLE, as_of=date(2026, 11, 15))  # semaine 46
    assert table["week"].max() == "2026-S46"


def test_missing_column_is_explained():
    with pytest.raises(DataValidationError, match="taux_actes_grippe_sos"):
        parse(
            b"semaine;region;sursaud_cl_age_gene;taux_passages_grippe_sau;taux_hospit_grippe_sau\n",
            as_of=TODAY,
        )


def test_fetch_uses_the_download(monkeypatch):
    monkeypatch.setattr(OdisseConnector, "download", lambda self: SAMPLE)
    assert len(OdisseConnector().fetch(TODAY)) == 13


def test_unknown_dataset_is_refused():
    with pytest.raises(DataValidationError, match="covid"):
        OdisseConnector("covid")
