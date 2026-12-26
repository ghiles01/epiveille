"""Filtres de lignes pour l'exploration d'un jeu de données."""

from __future__ import annotations

import math
from datetime import date
from typing import Any

import pandas as pd

from epiveille_ml.core.errors import DataValidationError
from epiveille_ml.data.type_detection import BOOLEAN_VALUES, detect_types


def _bound(value: Any, kind: str, column: str) -> int | float | date:
    """Valide une borne numérique ou une date civile au format ISO."""
    if kind == "number":
        if type(value) is int or (type(value) is float and math.isfinite(value)):
            return value
        raise DataValidationError(f"Borne numérique invalide pour « {column} ».")

    if isinstance(value, str):
        try:
            day = date.fromisoformat(value)
            if day.isoformat() == value:
                return day
        except ValueError:
            pass
    raise DataValidationError(f"Date invalide pour « {column} ». Format attendu : AAAA-MM-JJ.")


def _condition(series: pd.Series, kind: str, rule: dict[str, Any]) -> pd.Series:
    """Construit un masque sur la colonne originale, sans évaluer d'expression utilisateur."""
    column = rule["column"]
    op = rule.get("operator")
    fields = rule.keys() - {"column", "operator"}

    if op == "between" and kind in ("number", "date"):
        if not fields or not fields <= {"min", "max"}:
            raise DataValidationError(f"Précisez au moins une borne pour « {column} ».")
        low = _bound(rule["min"], kind, column) if "min" in rule else None
        high = _bound(rule["max"], kind, column) if "max" in rule else None
        if low is not None and high is not None and low > high:
            raise DataValidationError(f"Les bornes de « {column} » sont inversées.")

        if kind == "date":
            # Comparer les jours entiers, y compris les heures du dernier jour.
            values = pd.to_datetime(series, format="mixed", errors="coerce").dt.date
        else:
            values = pd.to_numeric(series, errors="coerce").replace([math.inf, -math.inf], pd.NA)
        mask = values.notna()
        if low is not None:
            mask &= values >= low
        if high is not None:
            mask &= values <= high
        return mask

    if kind == "boolean" and op == "equals" and fields == {"value"}:
        if not isinstance(rule["value"], bool):
            raise DataValidationError(f"Choisissez vrai ou faux pour « {column} ».")
        flags = series.astype("string").str.strip().str.lower().map(BOOLEAN_VALUES)
        return flags.eq(rule["value"])

    if kind in ("text", "category"):
        text = series.astype("string")
        if op == "in" and fields == {"values"}:
            options = rule["values"]
            if (
                not isinstance(options, list)
                or not options
                or not all(isinstance(item, str) for item in options)
            ):
                raise DataValidationError(f"Sélection invalide pour « {column} ».")
            return text.isin(options)
        if op in ("equals", "contains") and fields == {"value"}:
            value = rule["value"]
            if not isinstance(value, str) or not value.strip():
                raise DataValidationError(f"Texte attendu pour « {column} ».")
            if op == "equals":
                return text.eq(value)
            return text.str.contains(value, case=False, regex=False, na=False)

    raise DataValidationError(f"Filtre invalide pour « {column} » de type {kind}.")


def apply_filters(df: pd.DataFrame, filters: list[dict[str, Any]]) -> pd.DataFrame:
    """Combine les critères par ET et les valeurs d'une sélection par OU.

    Les bornes de « between » sont inclusives. Une ligne sans valeur dans une
    colonne filtrée est écartée. L'ordre, les index et les types sont conservés.
    """
    if not isinstance(filters, list):
        raise DataValidationError("Les filtres doivent former une liste.")
    if not filters:
        return df.copy()

    columns = []
    for rule in filters:
        if not isinstance(rule, dict) or not isinstance(rule.get("column"), str):
            raise DataValidationError("Chaque filtre doit désigner une colonne.")
        column = rule["column"]
        if column not in df.columns:
            raise DataValidationError(f"Colonne introuvable : {column}")
        columns.append(column)

    # Détecter chaque type une seule fois, avant toute réduction du jeu.
    types = detect_types(df[list(dict.fromkeys(columns))])
    mask = pd.Series(True, index=df.index)
    for rule in filters:
        column = rule["column"]
        mask &= _condition(df[column], types[column], rule).fillna(False)
    return df.loc[mask].copy()
