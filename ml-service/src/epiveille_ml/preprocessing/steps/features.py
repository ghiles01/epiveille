"""Création de variables. (Lot 2)"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from epiveille_ml.core.errors import DataValidationError, InvalidParamsError
from epiveille_ml.core.registry import Param, register
from epiveille_ml.data.epidemic import calendar
from epiveille_ml.data.type_detection import detect_types
from epiveille_ml.preprocessing.steps.base import BaseStep


class _Feature(BaseStep):
    """Contrôles communs aux variables créées dans une recette."""

    @staticmethod
    def _check(df: pd.DataFrame, inputs: list[str], outputs: list[str]) -> None:
        for name in inputs:
            if not name.strip():
                raise InvalidParamsError("Indiquez les colonnes à utiliser.")
            if name not in df.columns:
                raise DataValidationError(f"Colonne introuvable : {name}")
        for name in outputs:
            if not name.strip():
                raise InvalidParamsError("Indiquez le nom de la nouvelle colonne.")
            if name in df.columns:
                raise DataValidationError(f"La colonne {name} existe déjà.")

    @staticmethod
    def _numeric(df: pd.DataFrame, name: str) -> pd.Series:
        if name not in df.select_dtypes(include="number", exclude=["timedelta", "complex"]):
            raise DataValidationError(f"La colonne {name} doit être numérique.")
        if np.isinf(df[name]).any():
            raise DataValidationError(f"La colonne {name} contient une valeur infinie.")
        return df[name].astype(float)

    @staticmethod
    def _dates(series: pd.Series) -> pd.Series:
        # Une date relative ou sans année ferait dépendre le rejeu de la date du jour.
        if not series.dropna().astype(str).str.contains(r"\d{4}").all():
            raise DataValidationError(f"Date invalide dans {series.name}.")
        try:
            dates = pd.to_datetime(series, format="mixed", errors="raise")
            return dates.dt.normalize()
        except (ValueError, TypeError, AttributeError, OverflowError) as exc:
            raise DataValidationError(f"Date invalide dans {series.name}.") from exc


class _DateParts(_Feature):
    """Extrait la semaine ISO, le mois civil et la saison grippale."""

    def __init__(self, column: str) -> None:
        self.column = column

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        self._check(df, [self.column], ["week", "month", "season"])
        if pd.api.types.is_numeric_dtype(df[self.column]):
            raise DataValidationError(f"Date invalide dans {self.column}.")
        dates = self._dates(df[self.column])
        result = df.copy()
        result["week"] = dates.dt.isocalendar().week
        result["month"] = dates.dt.month.astype("Int64")
        weeks = dates.map(calendar.week_of, na_action="ignore")
        result["season"] = weeks.map(calendar.season, na_action="ignore")
        return result


class _WeeklyFeature(_Feature):
    """Indexe les observations par groupe et semaine, même si le tableau est désordonné."""

    def __init__(self, column: str, group_by: str = "region_code") -> None:
        self.column = column
        self.groups = [name.strip() for name in group_by.split(",") if name.strip()]
        if not self.groups or len(set(self.groups)) != len(self.groups):
            raise InvalidParamsError("Indiquez des colonnes de regroupement distinctes.")
        self.time_column: str
        self.history: pd.Series | None = None

    def _observations(self, df: pd.DataFrame) -> pd.Series:
        self._check(df, [self.column, self.time_column, *self.groups], [])
        if df[self.groups].isna().any().any():
            raise DataValidationError("Les colonnes de regroupement contiennent des valeurs vides.")
        values = self._numeric(df, self.column)
        time = df[self.time_column]
        if time.isna().any():
            raise DataValidationError(f"Date ou semaine manquante dans {self.time_column}.")
        text = time.astype(str).str.strip()
        if text.str.fullmatch(r"\d{4}(?:-S)?\d{2}").all():
            weeks = text.str.replace(r"^(\d{4})(\d{2})$", r"\1-S\2", regex=True)
            try:
                dates = weeks.map(calendar.monday)
            except ValueError as exc:
                raise DataValidationError(f"Semaine ISO invalide dans {self.time_column}.") from exc
        else:
            dates = self._dates(text)
            if dates.isna().any():
                raise DataValidationError(f"Date invalide dans {self.time_column}.")

        # Le jour ordinal 1 est un lundi. Chaque bloc de sept jours forme une semaine.
        numbers = dates.map(lambda day: (day.toordinal() - 1) // 7).astype("int64")
        index = pd.MultiIndex.from_arrays([*(df[name] for name in self.groups), numbers])
        if not index.is_unique:
            raise DataValidationError(
                "Plusieurs observations par semaine et groupe. Précisez le regroupement."
            )
        return pd.Series(values.to_numpy(), index=index)

    def fit(self, df: pd.DataFrame) -> _WeeklyFeature:
        self.history = None
        candidates = [name for name in df if name != self.column and name not in self.groups]
        names = {name.strip().lower(): name for name in candidates}
        for key in ("week", "semaine", "date_complet", "date", "jour"):
            if key not in names:
                continue
            name = names[key]
            # Le numéro de semaine seul, produit par date_parts, ne donne pas l'année.
            if key in ("week", "semaine"):
                text = df[name].dropna().astype(str).str.strip()
                if not text.empty and text.str.fullmatch(r"\d{1,2}").all():
                    continue
            self.time_column = name
            break
        else:
            types = detect_types(df[candidates])
            dates = [name for name, kind in types.items() if kind == "date"]
            if len(dates) != 1:
                raise DataValidationError(
                    "Colonne temporelle introuvable ou ambiguë. Utilisez week, semaine ou date."
                )
            self.time_column = dates[0]
        self.history = self._observations(df)
        return self

    def _previous(self, df: pd.DataFrame, offsets: list[int]) -> dict[int, np.ndarray]:
        if self.history is None:
            raise RuntimeError("Appeler fit() avant transform().")
        current = self._observations(df)
        # Au rejeu, la ligne fournie prime sur la même semaine de l'entraînement.
        history = self.history[~self.history.index.isin(current.index)]
        available = current if history.empty else pd.concat([history, current])
        groups = [df[name] for name in self.groups]
        weeks = current.index.get_level_values(-1)
        previous = {}
        for offset in offsets:
            keys = pd.MultiIndex.from_arrays([*groups, weeks - offset])
            previous[offset] = available.reindex(keys).to_numpy()
        return previous


class _Lags(_WeeklyFeature):
    """Ajoute une colonne par décalage calendaire demandé."""

    def __init__(self, lags: str = "1,2,3", **params: Any) -> None:
        super().__init__(**params)
        try:
            self.offsets = [int(value) for value in lags.split(",")]
        except ValueError as exc:
            raise InvalidParamsError("Les décalages doivent être des entiers.") from exc
        if min(self.offsets) < 1 or len(set(self.offsets)) != len(self.offsets):
            raise InvalidParamsError("Les décalages doivent être positifs et distincts.")

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        self._check(df, [], [f"{self.column}_lag{offset}" for offset in self.offsets])
        result = df.copy()
        for offset, values in self._previous(df, self.offsets).items():
            result[f"{self.column}_lag{offset}"] = values
        return result


class _RollingMean(_WeeklyFeature):
    """Moyenne des semaines consécutives, semaine courante comprise."""

    def __init__(self, window: int = 3, **params: Any) -> None:
        super().__init__(**params)
        self.window = window

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        name = f"{self.column}_rolling_mean_{self.window}"
        self._check(df, [], [name])
        values = self._previous(df, list(range(self.window)))
        result = df.copy()
        result[name] = np.mean(list(values.values()), axis=0)
        return result


class _Ratio(_Feature):
    """Laisse le rapport vide si le dénominateur est nul."""

    def __init__(self, numerator: str, denominator: str, name: str) -> None:
        self.numerator = numerator
        self.denominator = denominator
        self.name = name

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        self._check(df, [self.numerator, self.denominator], [self.name])
        numerator = self._numeric(df, self.numerator)
        denominator = self._numeric(df, self.denominator)
        result = df.copy()
        result[self.name] = numerator / denominator.mask(denominator == 0)
        return result


@register(
    "preprocessing",
    "date_parts",
    "Éléments d'une date",
    description="Ajoute semaine, mois et saison.",
    implemented=True,
    params=(Param("column", "str", "", "Colonne de date"),),
)
def date_parts(**params: Any) -> Any:
    return _DateParts(**params)


@register(
    "preprocessing",
    "lags",
    "Valeurs précédentes",
    description="Ajoute les valeurs des semaines passées.",
    implemented=True,
    params=(
        Param("column", "str", "", "Colonne"),
        Param("lags", "str", "1,2,3", "Décalages (semaines)"),
        Param("group_by", "str", "region_code", "Grouper par"),
    ),
)
def lags(**params: Any) -> Any:
    return _Lags(**params)


@register(
    "preprocessing",
    "rolling_mean",
    "Moyenne glissante",
    description="Ajoute une moyenne sur plusieurs semaines.",
    implemented=True,
    params=(
        Param("column", "str", "", "Colonne"),
        Param("window", "int", 3, "Fenêtre (semaines)", min=2, max=52),
        Param("group_by", "str", "region_code", "Grouper par"),
    ),
)
def rolling_mean(**params: Any) -> Any:
    return _RollingMean(**params)


@register(
    "preprocessing",
    "ratio",
    "Rapport entre colonnes",
    description="Ajoute numérateur / dénominateur.",
    implemented=True,
    params=(
        Param("numerator", "str", "", "Numérateur"),
        Param("denominator", "str", "", "Dénominateur"),
        Param("name", "str", "", "Nom de la nouvelle colonne"),
    ),
)
def ratio(**params: Any) -> Any:
    return _Ratio(**params)
