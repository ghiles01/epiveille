"""Évaluation « comme dans la vraie vie », semaine après semaine. (T2)

On entraîne le modèle sur les saisons passées seulement. Puis, pour chaque semaine de la
saison testée, on prévoit avec les seules données connues cette semaine-là, et on compare
aux valeurs observées ensuite. Aucune donnée du futur n'est utilisée.
"""

from __future__ import annotations

from datetime import timedelta
from typing import TYPE_CHECKING, Any

from epiveille_ml.core import registry
from epiveille_ml.core.errors import DataValidationError
from epiveille_ml.data.epidemic import calendar
from epiveille_ml.data.epidemic.forecast_table import TARGET
from epiveille_ml.ml.forecasting.base import QUANTILES, quantile_column, table_at

if TYPE_CHECKING:
    import pandas as pd


def backtest(
    forecaster_key: str,
    observations: pd.DataFrame,
    test_season: str,
    horizons: tuple[int, ...] = (1, 2),
    params: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Entraîne sur les saisons avant test_season, puis prévoit chaque semaine de test_season.

    Renvoie :
        forecaster, test_season, trained_until (dernière semaine d'entraînement), weeks,
        metrics : par horizon, n, mae (erreur absolue moyenne de q50), coverage (part des
                  valeurs observées dans l'intervalle q10-q90, idéalement 0,8), mean_width,
        predictions : la table des prévisions, avec la valeur observée (actual).
    """
    import pandas as pd

    start_year = int(test_season[:4])
    season_start = calendar.monday(f"{start_year}-S{calendar.SEASON_START_WEEK}")
    mondays = observations["week"].map(calendar.monday)

    train = observations[mondays < season_start]
    if train.empty:
        raise DataValidationError(f"Aucune donnée avant la saison {test_season}.")
    test_weeks = sorted(
        week
        for week in observations.loc[observations["indicator"] == TARGET, "week"].unique()
        if calendar.season(week) == test_season and calendar.in_season(week)
    )
    if not test_weeks:
        raise DataValidationError(f"Aucune semaine observée dans la saison {test_season}.")

    model = registry.create("forecasting", forecaster_key, **(params or {})).fit(train)

    parts = []
    for week in test_weeks:
        known = observations[mondays <= calendar.monday(week)]
        parts.append(model.predict(max(horizons), QUANTILES, context=known))
    predictions = pd.concat(parts, ignore_index=True)
    predictions = predictions[predictions["horizon"].isin(horizons)]

    # Valeurs réellement observées ensuite (l'évaluation, elle, a le droit de les connaître).
    truth = table_at(observations)
    actual = pd.concat(
        [
            truth[["region_code", "age_group", "week", f"target_h{h}"]]
            .rename(columns={f"target_h{h}": "actual"})
            .assign(horizon=h)
            for h in horizons
        ]
    )
    predictions = predictions.merge(
        actual, on=["region_code", "age_group", "week", "horizon"], how="left"
    )

    low, mid, high = (quantile_column(q) for q in QUANTILES)
    metrics = {}
    for horizon in horizons:
        scored = predictions[(predictions["horizon"] == horizon) & predictions["actual"].notna()]
        inside = (scored["actual"] >= scored[low]) & (scored["actual"] <= scored[high])
        metrics[horizon] = {
            "n": len(scored),
            "mae": float((scored["actual"] - scored[mid]).abs().mean()),
            "coverage": float(inside.mean()),
            "mean_width": float((scored[high] - scored[low]).mean()),
        }

    trained_until = calendar.week_of(season_start - timedelta(days=1))
    return {
        "forecaster": forecaster_key,
        "test_season": test_season,
        "trained_until": trained_until,
        "weeks": len(test_weeks),
        "metrics": metrics,
        "predictions": predictions,
    }
