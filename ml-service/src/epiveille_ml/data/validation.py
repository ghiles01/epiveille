"""Contrôle des données reçues : format, types, valeurs plausibles. (Lot 1)

Prévu avec Pandera (à ajouter à requirements.txt)."""

from __future__ import annotations

import pandas as pd
import pandera.pandas as pa

from epiveille_ml.core.errors import DataValidationError
from epiveille_ml.data.connectors import odisse
from epiveille_ml.data.connectors.base import METROPOLE_REGIONS
from epiveille_ml.data.epidemic import calendar


def validate(df: pd.DataFrame, source: str) -> pd.DataFrame:
    """Renvoie df si les données sont correctes, lève DataValidationError sinon.

    source : "sentinelles", "odisse" ou "upload".
    """

    # Vérification de la source
    if source not in {"sentinelles", "odisse", "upload"}:
        raise DataValidationError(f"Source inconnue : {source}")

    # Contrôles communs à toutes les sources
    if df.empty:
        raise DataValidationError("Le jeu de données est vide.")

    if df.columns.duplicated().any():
        raise DataValidationError("Le jeu de données contient des colonnes dupliquées.")

    if df.isna().all().all():
        raise DataValidationError("Toutes les valeurs du jeu de données sont manquantes.")

    # Les fichiers importés peuvent avoir une structure quelconque
    if source == "upload":
        return df

    # Règles spécifiques à chaque source épidémiologique
    if source == "sentinelles":
        indicators = ["sentinelles_inc100"]
        age_groups = ["tous"]
    else:
        indicators = list(odisse.INDICATORS.values())
        age_groups = list(odisse.AGE_GROUPS.values())

    # Schéma commun des données après collecte
    schema = pa.DataFrameSchema(
        {
            "region_code": pa.Column(
                str,
                checks=pa.Check.isin(METROPOLE_REGIONS),
                nullable=False,
            ),
            "week": pa.Column(
                str,
                checks=pa.Check.str_matches(r"^\d{4}-S\d{2}$"),
                nullable=False,
            ),
            "indicator": pa.Column(
                str,
                checks=pa.Check.isin(indicators),
                nullable=False,
            ),
            "age_group": pa.Column(
                str,
                checks=pa.Check.isin(age_groups),
                nullable=False,
            ),
            "value": pa.Column(
                float,
                checks=[
                    pa.Check.ge(0),
                    pa.Check.lt(float("inf")),
                ],
                nullable=False,
            ),
        }
    )

    # Validation du schéma avec Pandera
    try:
        schema.validate(df, lazy=True)
    except pa.errors.SchemaErrors as error:
        raise DataValidationError(
            f"Données invalides pour {source} : {error.failure_cases}"
        ) from error

    # Vérification de l'existence réelle des semaines ISO
    for week in df["week"].unique():
        try:
            calendar.monday(week)
        except ValueError as error:
            raise DataValidationError(f"Semaine ISO invalide : {week}") from error

    return df
