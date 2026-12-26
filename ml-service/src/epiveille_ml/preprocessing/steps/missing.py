"""Valeurs manquantes. (Lot 2)"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import pandas as pd

from epiveille_ml.core.errors import DataValidationError
from epiveille_ml.core.registry import Param, register
from epiveille_ml.data.epidemic import calendar
from epiveille_ml.preprocessing.steps.base import BaseStep

if TYPE_CHECKING:
    from sklearn.impute import KNNImputer


class _ColumnStep(BaseStep):
    """Sélection commune aux deux traitements des valeurs manquantes."""

    def __init__(self, columns: str = "") -> None:
        names = [name.strip() for name in columns.split(",") if name.strip()]
        self.columns = list(dict.fromkeys(names))

    def _check_columns(self, df: pd.DataFrame, columns: list[str]) -> None:
        missing = [name for name in columns if name not in df.columns]
        if missing:
            raise DataValidationError(f"Colonnes introuvables : {', '.join(missing)}")


class _Impute(_ColumnStep):
    """Apprend les valeurs de remplacement sur les données d'entraînement."""

    def __init__(self, strategy: str = "median", columns: str = "") -> None:
        super().__init__(columns)
        self.strategy = strategy
        self.selected: list[str] | None = None
        self.values: dict[str, Any] = {}
        self.knn: KNNImputer | None = None
        self.time_column: str | None = None
        self.groups: list[str] = []

    def fit(self, df: pd.DataFrame) -> _Impute:
        self.selected = None
        self.values = {}
        self.knn = None
        self.time_column = None
        self.groups = []
        self._check_columns(df, self.columns)
        columns = self.columns or list(df.columns)
        if self.strategy == "ffill":
            # Les formats commun, Sentinelles et Odissé utilisent des noms différents.
            times = ("semaine", "date_complet", "week", "date", "jour")
            keys = (
                "region_code",
                "geo_insee",
                "region",
                "indicator",
                "age_group",
                "sursaud_cl_age_gene",
            )
            self.time_column = next((name for name in times if name in df), None)
            self.groups = [name for name in keys if name in df]
            columns = [name for name in columns if name not in (*self.groups, self.time_column)]
        if self.strategy in ("mean", "median", "knn"):
            numeric = df.select_dtypes(include="number").columns
            columns = self.columns or list(numeric)
            for name in columns:
                if name not in numeric:
                    raise DataValidationError(f"La colonne {name} doit être numérique.")

        for name in columns:
            series = df[name]
            if self.strategy == "ffill":
                continue
            if series.isna().all():
                raise DataValidationError(f"Aucune valeur connue dans la colonne {name}.")
            if self.strategy == "mean":
                self.values[name] = series.mean()
            elif self.strategy == "median":
                self.values[name] = series.median()
            elif self.strategy == "most_frequent":
                self.values[name] = series.mode().iloc[0]

        if self.strategy == "knn" and columns:
            from sklearn.impute import KNNImputer

            self.knn = KNNImputer().fit(df[columns])
        self.selected = columns
        return self

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        if self.selected is None:
            raise RuntimeError("Appeler fit() avant transform().")
        columns = self.selected
        self._check_columns(df, columns)
        result = df.copy()
        if not columns or df.empty:
            return result
        if self.strategy == "ffill":
            self._check_columns(df, self.groups)
            if self.groups and df[self.groups].isna().any().any():
                raise DataValidationError("Le regroupement exige des identifiants renseignés.")

            # Les positions restent uniques même quand plusieurs lignes ont le même index.
            ordered = df.reset_index(drop=True)
            if self.time_column is not None:
                self._check_columns(df, [self.time_column])
                time = ordered[self.time_column]
                if time.isna().any():
                    raise DataValidationError(f"Date ou semaine manquante dans {self.time_column}.")
                text = time.astype(str).str.strip()
                if text.str.fullmatch(r"\d{4}(?:-S)?\d{2}").all():
                    weeks = text.str.replace(r"^(\d{4})(\d{2})$", r"\1-S\2", regex=True)
                    try:
                        dates = weeks.map(calendar.monday)
                    except ValueError as exc:
                        raise DataValidationError("Semaine ISO invalide.") from exc
                else:
                    dates = pd.to_datetime(text, format="ISO8601", errors="coerce")
                    if dates.isna().any() or not text.str.match(r"\d{4}-\d{2}-\d{2}").all():
                        raise DataValidationError(f"Date invalide dans {self.time_column}.")
                ordered = ordered.loc[dates.sort_values(kind="stable").index]

            if self.groups:
                filled = ordered.groupby(self.groups, sort=False, observed=True)[columns].ffill()
            else:
                filled = ordered[columns].ffill()
            filled = filled.sort_index()
            filled.index = df.index
            result[columns] = filled
        elif self.knn is not None:
            result[columns] = self.knn.transform(df[columns])
        else:
            for name, value in self.values.items():
                series = df[name]
                if not series.isna().any():
                    continue
                if self.strategy in ("mean", "median"):
                    series = series.astype(float)
                result[name] = series.fillna(value)
        return result


class _DropMissingRows(_ColumnStep):
    """Retire les lignes incomplètes en conservant les index d'origine."""

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        self._check_columns(df, self.columns)
        return df.dropna(subset=self.columns or None)


@register(
    "preprocessing",
    "impute",
    "Remplir les valeurs manquantes",
    implemented=True,
    description="Remplace les trous par une valeur calculée.",
    params=(
        Param(
            "strategy",
            "choice",
            "median",
            "Méthode",
            choices=("mean", "median", "most_frequent", "knn", "ffill"),
        ),
        Param(
            "columns", "str", "", "Colonnes", help="Noms séparés par des virgules. Vide = toutes."
        ),
    ),
)
def impute(**params: Any) -> Any:
    return _Impute(**params)


@register(
    "preprocessing",
    "drop_missing_rows",
    "Supprimer les lignes incomplètes",
    implemented=True,
    description="Retire les lignes avec des valeurs manquantes.",
    params=(
        Param(
            "columns", "str", "", "Colonnes", help="Noms séparés par des virgules. Vide = toutes."
        ),
    ),
)
def drop_missing_rows(**params: Any) -> Any:
    return _DropMissingRows(**params)
