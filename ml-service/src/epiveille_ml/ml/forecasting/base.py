"""Socle commun des modèles de prévision.

Tous les modèles travaillent sur la table de prévision (data/epidemic/forecast_table.py) :
une ligne par région, semaine et classe d'âge, avec ce qu'on sait cette semaine-là.

Forme commune (interface Forecaster, core/interfaces.py) :
    model.fit(observations)          # observations au format commun (format « long »)
    model.predict(2)                 # prévisions à 1 et 2 semaines, avec quantiles

predict prévoit à partir de la dernière semaine connue. Pour prévoir à partir d'une autre
date (backtest), on lui passe les observations connues à cette date : context=...
"""

from __future__ import annotations

from datetime import timedelta
from typing import TYPE_CHECKING

from epiveille_ml.core.errors import DataValidationError, InvalidParamsError
from epiveille_ml.data.epidemic import calendar
from epiveille_ml.data.epidemic.forecast_table import HORIZONS, TARGET, build_forecast_table

if TYPE_CHECKING:
    import pandas as pd

QUANTILES = (0.1, 0.5, 0.9)


def quantile_column(quantile: float) -> str:
    """Nom de la colonne d'un quantile : 0.1 -> q10, 0.5 -> q50, 0.9 -> q90."""
    return f"q{round(quantile * 100):02d}"


def parse_quantiles(text: str) -> tuple[float, ...]:
    """« 0.1,0.5,0.9 » -> (0.1, 0.5, 0.9), triés. Lève InvalidParamsError si invalide."""
    try:
        values = tuple(sorted({float(part) for part in text.split(",") if part.strip()}))
    except ValueError:
        raise InvalidParamsError(f"Quantiles invalides : {text!r}") from None
    if not values or any(not 0 < value < 1 for value in values):
        raise InvalidParamsError("Les quantiles doivent être entre 0 et 1 (exclus).")
    if 0.5 not in values:
        raise InvalidParamsError("Les quantiles doivent contenir 0.5 (la médiane).")
    return values


def last_known_day(observations: pd.DataFrame):
    """Le dimanche de la dernière semaine présente dans les observations."""
    if observations.empty:
        raise DataValidationError("Aucune observation.")
    return calendar.monday(observations["week"].max()) + timedelta(days=6)


def table_at(observations: pd.DataFrame) -> pd.DataFrame:
    """La table de prévision construite avec tout ce que contiennent les observations."""
    return build_forecast_table(observations, as_of=last_known_day(observations))


class TableForecaster:
    """Classe mère : fit/predict communs. Les enfants codent _fit_table et _point."""

    max_horizon = max(HORIZONS)
    fitted_quantiles: tuple[float, ...] | None = None  # None : n'importe quels quantiles

    def fit(self, history: pd.DataFrame) -> TableForecaster:
        """Apprend sur les observations au format commun (seulement les cibles connues)."""
        self.history_ = history
        table = table_at(history)
        self._fit_table(table, history)
        return self

    def predict(
        self,
        horizon_weeks: int = 2,
        quantiles: tuple[float, ...] = QUANTILES,
        context: pd.DataFrame | None = None,
    ) -> pd.DataFrame:
        """Prévisions à 1..horizon_weeks semaines, depuis la dernière semaine connue.

        Une ligne par région, classe d'âge et horizon. Colonnes : region_code, age_group,
        week (dernière semaine connue), horizon, target_week, puis une colonne par quantile
        (q10, q50, q90). Les quantiles sont croissants et jamais négatifs.
        """
        import numpy as np
        import pandas as pd

        if not hasattr(self, "history_"):
            raise DataValidationError("Le modèle doit être entraîné (fit) avant de prévoir.")
        if not 1 <= horizon_weeks <= self.max_horizon:
            raise InvalidParamsError(f"L'horizon doit être entre 1 et {self.max_horizon} semaines.")
        quantiles = tuple(sorted(quantiles))
        if self.fitted_quantiles is not None and not set(quantiles) <= set(self.fitted_quantiles):
            raise InvalidParamsError(
                f"Ce modèle a été entraîné pour les quantiles {self.fitted_quantiles}."
            )

        observations = self.history_ if context is None else context
        table = table_at(observations)
        rows = table[table["week"] == table["week"].max()]
        rows = rows[rows[TARGET].notna()].reset_index(drop=True)

        parts = []
        for horizon in range(1, horizon_weeks + 1):
            values = np.asarray(self._quantiles(rows, observations, horizon, quantiles), float)
            values = np.clip(np.sort(values, axis=1), 0, None)  # croissants, jamais négatifs
            part = rows[["region_code", "age_group", "week"]].copy()
            part["horizon"] = horizon
            part["target_week"] = part["week"].map(lambda week, h=horizon: calendar.shift(week, h))
            for index, quantile in enumerate(quantiles):
                part[quantile_column(quantile)] = values[:, index]
            parts.append(part)
        return pd.concat(parts, ignore_index=True)

    # À coder par les enfants -------------------------------------------------------------

    def _fit_table(self, table: pd.DataFrame, history: pd.DataFrame) -> None:
        raise NotImplementedError

    def _quantiles(self, rows, observations, horizon: int, quantiles) -> object:
        """Un tableau (lignes × quantiles) pour cet horizon."""
        raise NotImplementedError


class ResidualIntervalForecaster(TableForecaster):
    """Prévision ponctuelle + intervalle tiré des erreurs passées du même modèle.

    À l'entraînement, on mesure les erreurs (vraie valeur - prévision) sur l'historique ;
    l'intervalle à 80 % va du 10e au 90e centile de ces erreurs.
    """

    def _fit_table(self, table: pd.DataFrame, history: pd.DataFrame) -> None:
        import numpy as np

        self.residuals_: dict[int, np.ndarray] = {}
        for horizon in HORIZONS:
            known = table[table[f"target_h{horizon}"].notna() & table[TARGET].notna()]
            if known.empty:
                raise DataValidationError("Pas assez d'historique pour entraîner le modèle.")
            point = np.asarray(self._point(known, history, horizon), float)
            residuals = known[f"target_h{horizon}"].to_numpy(float) - point
            self.residuals_[horizon] = residuals[np.isfinite(residuals)]

    def _quantiles(self, rows, observations, horizon: int, quantiles):
        import numpy as np

        point = np.asarray(self._point(rows, observations, horizon), float)
        offsets = np.quantile(self.residuals_[horizon], quantiles)
        return point[:, None] + offsets[None, :]

    def _point(self, rows, observations, horizon: int):
        raise NotImplementedError
