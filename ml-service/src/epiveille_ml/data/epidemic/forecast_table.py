"""Table de prévision : une ligne par région, semaine et classe d'âge. (Lot 1)

C'est le jeu d'entraînement des modèles de prévision (lot 3). Pour une ligne de la semaine t
(la dernière connue), les variables décrivent ce qu'on sait à t, et les cibles ce qu'il
faudra prédire : la valeur de l'indicateur suivi en t+1 et t+2.

Colonnes : docs/data_dictionary.md, section 3.
"""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from epiveille_ml.core.errors import DataValidationError
from epiveille_ml.data.epidemic import calendar
from epiveille_ml.data.regions import neighbors

if TYPE_CHECKING:
    import pandas as pd

TARGET = "urgences_taux"
FEATURE_INDICATORS = ("urgences_taux", "hospit_taux", "sos_taux")
SENTINELLES = "sentinelles_inc100"  # une seule classe d'âge : « tous »
LAGS = (1, 2, 3)
HORIZONS = (1, 2)
KEYS = ["region_code", "week", "age_group"]


def build_forecast_table(
    observations: pd.DataFrame, as_of: date, target: str = TARGET
) -> pd.DataFrame:
    """Construit la table à partir des observations au format commun.

    N'utilise que les semaines connues à la date as_of : rien du futur. Les cibles des
    dernières semaines sont vides (on ne les connaît pas encore) : ce sont les lignes
    à prédire.
    """
    import numpy as np

    last_week = calendar.week_of(as_of)
    obs = observations[observations["week"] <= last_week]
    if obs.empty:
        raise DataValidationError(f"Aucune observation connue au {as_of}.")
    if target not in set(obs["indicator"]):
        raise DataValidationError(f"Indicateur à prévoir absent des observations : {target}")

    # Une colonne par indicateur suivi, une ligne par région, semaine et classe d'âge.
    wide = (
        obs[obs["indicator"].isin(FEATURE_INDICATORS)]
        .pivot_table(index=KEYS, columns="indicator", values="value", aggfunc="last")
        .reset_index()
    )
    wide.columns.name = None
    for indicator in FEATURE_INDICATORS:
        if indicator not in wide:
            wide[indicator] = np.nan

    # Sentinelles n'existe que tous âges confondus : la même valeur pour chaque classe d'âge.
    senti = obs[(obs["indicator"] == SENTINELLES) & (obs["age_group"] == "tous")]
    senti = senti[["region_code", "week", "value"]].rename(columns={"value": SENTINELLES})
    table = wide.merge(senti, on=["region_code", "week"], how="left")
    indicators = [*FEATURE_INDICATORS, SENTINELLES]

    # Valeurs des semaines précédentes, par décalage de calendrier (robuste aux trous).
    table["_monday"] = table["week"].map(calendar.monday)
    values = table[["region_code", "age_group", "_monday", *indicators]]
    for lag in LAGS:
        table = _join_offset(table, values, indicators, weeks=-lag, suffix=f"_lag{lag}")

    # Cibles : la valeur de l'indicateur suivi 1 et 2 semaines plus tard, si déjà connue.
    targets = values[["region_code", "age_group", "_monday", target]]
    for horizon in HORIZONS:
        table = _join_offset(table, targets, [target], weeks=horizon, suffix=f"_h{horizon}")
        table = table.rename(columns={f"{target}_h{horizon}": f"target_h{horizon}"})

    # Tendance sur deux semaines : évolution relative (vide si la base est nulle).
    before = table[f"{target}_lag2"]
    table["trend_2w"] = (table[target] - before) / before.where(before > 0)

    # Situation des régions voisines : moyenne de l'indicateur suivi chez elles, même semaine.
    table["neighbors_mean"] = _neighbors_mean(table, target)

    # Calendrier.
    table["week_of_year"] = table["week"].str[-2:].astype(int)
    table["season"] = table["week"].map(calendar.season)
    table["week_of_season"] = table["week"].map(calendar.week_of_season)
    table["in_season"] = table["week"].map(calendar.in_season)
    table["atypical_season"] = table["season"].isin(calendar.ATYPICAL_SEASONS)

    table = table.drop(columns="_monday")
    columns = [
        *KEYS,
        "season",
        "week_of_season",
        "week_of_year",
        "in_season",
        "atypical_season",
        *indicators,
        *(f"{name}_lag{lag}" for lag in LAGS for name in indicators),
        "trend_2w",
        "neighbors_mean",
        *(f"target_h{horizon}" for horizon in HORIZONS),
    ]
    return table[columns].sort_values(KEYS).reset_index(drop=True)


def _join_offset(table, values, columns, weeks: int, suffix: str):
    """Ajoute les colonnes « columns » de la semaine décalée de « weeks » semaines."""
    import pandas as pd

    shifted = values.copy()
    # La valeur de la semaine s est la valeur « décalée » de la semaine s - weeks.
    shifted["_monday"] = shifted["_monday"] - pd.Timedelta(weeks=weeks)
    shifted = shifted.rename(columns={name: f"{name}{suffix}" for name in columns})
    keep = ["region_code", "age_group", "_monday", *(f"{name}{suffix}" for name in columns)]
    return table.merge(shifted[keep], on=["region_code", "age_group", "_monday"], how="left")


def _neighbors_mean(table, target: str):
    """Pour chaque ligne : moyenne de « target » dans les régions voisines, même semaine."""
    import pandas as pd

    links = pd.DataFrame(
        [(region, other) for region, others in neighbors().items() for other in others],
        columns=["region_code", "neighbor"],
    )
    values = table[["region_code", "week", "age_group", target]].rename(
        columns={"region_code": "neighbor", target: "_value"}
    )
    means = (
        links.merge(values, on="neighbor")
        .groupby(["region_code", "week", "age_group"], as_index=False)["_value"]
        .mean()
    )
    merged = table[["region_code", "week", "age_group"]].merge(
        means, on=["region_code", "week", "age_group"], how="left"
    )
    return merged["_value"].to_numpy()
