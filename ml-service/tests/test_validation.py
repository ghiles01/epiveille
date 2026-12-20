"""Validation des imports utilisateur et du format commun des deux connecteurs."""

from datetime import date
from pathlib import Path

import pandas as pd
import pandera.pandas as pa
import pytest

from epiveille_ml.core.errors import DataValidationError
from epiveille_ml.data.connectors import odisse, sentinelles
from epiveille_ml.data.validation import validate

DATA = Path(__file__).parent / "data"
AS_OF = date(2026, 12, 2)


@pytest.fixture
def sentinelles_df():
    """Prépare une copie indépendante des observations Sentinelles pour chaque test."""
    return sentinelles.parse((DATA / "sentinelles_extrait.csv").read_bytes(), as_of=AS_OF)


@pytest.fixture
def odisse_df():
    """Convertit l'extrait local Odissé au format commun sans accès réseau."""
    return odisse.parse((DATA / "odisse_extrait.csv").read_bytes(), as_of=AS_OF)


def test_valid_sentinelles(sentinelles_df):
    """Accepte les observations Sentinelles sans modifier les données."""
    expected = sentinelles_df.copy()
    pd.testing.assert_frame_equal(validate(sentinelles_df, "sentinelles"), expected)


def test_valid_odisse(odisse_df):
    """Accepte les indicateurs et classes d'âge de l'extrait Odissé."""
    expected = odisse_df.copy()
    pd.testing.assert_frame_equal(validate(odisse_df, "odisse"), expected)


def test_upload_preserves_missing_values():
    """Conserve les valeurs manquantes pour le prétraitement ultérieur."""
    df = pd.DataFrame({"Age": [25, None, 45], "Ville": ["Lyon", "Paris", None]})
    expected = df.copy()
    pd.testing.assert_frame_equal(validate(df, "upload"), expected)


@pytest.mark.parametrize(
    ("df", "message"),
    [
        (pd.DataFrame(), "vide"),
        (pd.DataFrame({"Age": [None, None]}), "manquantes"),
        (pd.DataFrame([[25, 30]], columns=["Age", "Age"]), "colonnes dupliquées"),
    ],
    ids=["empty", "all-missing", "duplicate-columns"],
)
def test_invalid_upload(df, message):
    """Refuse les tableaux vides, entièrement manquants ou aux noms de colonnes dupliqués."""
    with pytest.raises(DataValidationError, match=message):
        validate(df, "upload")


def test_unknown_source():
    """Refuse une source inconnue même si le tableau contient des données."""
    with pytest.raises(DataValidationError, match="Source inconnue"):
        validate(pd.DataFrame({"Age": [25]}), "inconnue")


def test_negative_rate(sentinelles_df):
    """Refuse un taux négatif."""
    sentinelles_df.loc[0, "value"] = -100.0
    with pytest.raises(DataValidationError, match="value"):
        validate(sentinelles_df, "sentinelles")


def test_invalid_iso_week(odisse_df):
    """Refuse une semaine inexistante malgré un format AAAA-Sxx correct."""
    odisse_df.loc[0, "week"] = "2026-S99"
    with pytest.raises(DataValidationError, match="Semaine ISO invalide : 2026-S99"):
        validate(odisse_df, "odisse")


def test_invalid_region(sentinelles_df):
    """Refuse un code à deux chiffres absent du référentiel métropolitain."""
    sentinelles_df.loc[0, "region_code"] = "99"
    with pytest.raises(DataValidationError, match="region_code"):
        validate(sentinelles_df, "sentinelles")


def test_missing_indicator(sentinelles_df):
    """Signale l'absence de la colonne obligatoire indicator."""
    with pytest.raises(DataValidationError, match="indicator"):
        validate(sentinelles_df.drop(columns=["indicator"]), "sentinelles")


def test_multiple_errors(odisse_df):
    """Vérifie que Pandera signale les trois anomalies en une seule validation."""
    odisse_df.loc[0, "value"] = -50.0
    odisse_df.loc[1, "region_code"] = "99"
    odisse_df.loc[2, "age_group"] = "inconnu"

    with pytest.raises(DataValidationError) as error:
        validate(odisse_df, "odisse")

    cause = error.value.__cause__
    assert isinstance(cause, pa.errors.SchemaErrors)
    failures = cause.failure_cases
    assert set(zip(failures["column"], failures["index"], strict=True)) == {
        ("value", 0),
        ("region_code", 1),
        ("age_group", 2),
    }


@pytest.mark.parametrize(
    ("column", "value"),
    [
        ("indicator", "urgences_taux"),
        ("age_group", "5-14"),
        ("week", "2026-S1"),
        ("value", float("inf")),
        ("value", float("nan")),
        ("region_code", None),
    ],
    ids=["foreign-indicator", "age-group", "week-format", "infinite", "missing-rate", "no-region"],
)
def test_invalid_sentinelles_field(sentinelles_df, column, value):
    """Chaque anomalie isolée doit être attribuée à la bonne colonne."""
    sentinelles_df.loc[0, column] = value
    with pytest.raises(DataValidationError) as error:
        validate(sentinelles_df, "sentinelles")

    cause = error.value.__cause__
    assert isinstance(cause, pa.errors.SchemaErrors)
    assert column in cause.failure_cases["column"].tolist()


@pytest.mark.parametrize(
    ("column", "value"),
    [("indicator", "sentinelles_inc100"), ("age_group", "inconnu")],
)
def test_invalid_odisse_field(odisse_df, column, value):
    """Refuse un indicateur réservé à Sentinelles ou une classe d'âge inconnue."""
    odisse_df.loc[0, column] = value
    with pytest.raises(DataValidationError, match=column):
        validate(odisse_df, "odisse")


def test_odisse_accepts_school_age_group(odisse_df):
    """Accepte la classe 5-14 ans prévue par le connecteur mais absente de l'extrait filtré."""
    odisse_df.loc[0, "age_group"] = "5-14"
    assert validate(odisse_df, "odisse").loc[0, "age_group"] == "5-14"


def test_upload_preserves_duplicate_rows():
    """Laisse les lignes identiques disponibles pour le profil et le prétraitement."""
    df = pd.DataFrame({"Age": [25, 25], "Ville": ["Lyon", "Lyon"]})
    expected = df.copy()
    pd.testing.assert_frame_equal(validate(df, "upload"), expected)
