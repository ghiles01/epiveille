"""Table des événements, pour les règles d'association. (Lot 1)

Chaque semaine de saison est traduite en une liste d'événements : « forte hausse
Sentinelles », « urgences des 0-4 ans élevées », « région voisine en épidémie »,
« fin décembre »… Les événements de la semaine suivante sont ajoutés avec le préfixe
« suivante_ » : le lot 4 y cherche des règles du type « si les urgences pédiatriques
montent fort, alors l'épidémie démarre la semaine suivante ».

Rien du futur : seules les semaines connues à la date as_of sont lues, et le seuil
d'épidémie d'une saison ne dépend que des saisons précédentes.

Colonnes et liste des événements : docs/data_dictionary.md, section 3.
"""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING, Any

from epiveille_ml.core.errors import DataValidationError
from epiveille_ml.data.epidemic import calendar
from epiveille_ml.data.regions import neighbors

if TYPE_CHECKING:
    import pandas as pd

SENTINELLES = "sentinelles_inc100"
URGENCES = "urgences_taux"
SOS = "sos_taux"
NEXT_PREFIX = "suivante_"

DEFAULT_THRESHOLDS: dict[str, float] = {
    "hausse": 1.2,  # valeur > semaine précédente x 1,2
    "forte_hausse": 1.5,  # valeur > semaine précédente x 1,5
    "baisse": 0.8,  # valeur < semaine précédente x 0,8
    "ratio_0_4": 2.0,  # urgences 0-4 ans >= 2 x urgences tous âges
    "ratio_65": 1.0,  # urgences 65 ans et plus >= urgences tous âges
    "quantile_epidemie": 0.75,  # seuil d'épidémie : ce quantile des saisons précédentes
    "min_saisons": 3,  # saisons précédentes nécessaires pour fixer ce seuil
}

# Événements de calendrier : connus d'avance, donc jamais repris en « suivante_ ».
CALENDAR_EVENTS = ("fin_decembre", "janvier", "debut_saison", "fin_saison")


def build_events(
    observations: pd.DataFrame, as_of: date, thresholds: dict[str, Any] | None = None
) -> pd.DataFrame:
    """Une ligne par région et semaine de saison, avec la liste des événements observés.

    Colonnes : region_code, week, season, next_known, events. « next_known » est faux pour
    la dernière semaine connue : on ne sait pas encore ce qui se passe la semaine suivante.
    """
    import pandas as pd

    limits = _thresholds(thresholds)
    last_week = calendar.week_of(as_of)
    obs = observations[observations["week"] <= last_week]
    if obs.empty:
        raise DataValidationError(f"Aucune observation connue au {as_of}.")

    table = _wide(obs)
    table = table[table["week"].map(calendar.in_season)].reset_index(drop=True)
    if table.empty:
        raise DataValidationError(f"Aucune semaine de saison connue au {as_of}.")
    table["season"] = table["week"].map(calendar.season)
    table["_monday"] = pd.to_datetime(table["week"].map(calendar.monday))

    flags = pd.DataFrame(index=table.index)
    for indicator, name in ((SENTINELLES, "sentinelles"), (URGENCES, "urgences"), (SOS, "sos")):
        previous = _previous_week(table, indicator)
        base = previous.where(previous > 0)  # pas de variation relative depuis zéro
        flags[f"{name}_hausse"] = table[indicator] > base * limits["hausse"]
        flags[f"{name}_forte_hausse"] = table[indicator] > base * limits["forte_hausse"]
        flags[f"{name}_baisse"] = table[indicator] < base * limits["baisse"]

    flags["urgences_0_4_eleve"] = table["urgences_0_4"] >= table[URGENCES] * limits["ratio_0_4"]
    flags["urgences_65_eleve"] = table["urgences_65"] >= table[URGENCES] * limits["ratio_65"]

    # Épidémie : Sentinelles au-dessus du seuil de la région, fixé sur les saisons passées.
    threshold = _epidemic_thresholds(table, limits)
    flags["en_epidemie"] = table[SENTINELLES] >= threshold
    was = _previous_week(table.assign(_flag=flags["en_epidemie"].astype(float)), "_flag")
    flags["debut_epidemie"] = flags["en_epidemie"] & (was == 0)
    flags["voisine_en_epidemie"] = _neighbors_any(table, flags["en_epidemie"])

    number = table["week"].str[-2:].astype(int)
    position = table["week"].map(calendar.week_of_season)
    flags["fin_decembre"] = number >= 51
    flags["janvier"] = number <= 4
    flags["debut_saison"] = position <= 8
    flags["fin_saison"] = position >= 20

    flags = flags.fillna(False).astype(bool)

    # Conséquences : les événements de la semaine suivante, si elle est déjà connue.
    observed = [name for name in flags.columns if name not in CALENDAR_EVENTS]
    following = table[["region_code", "_monday"]].join(flags[observed])
    following["_monday"] = following["_monday"] - pd.Timedelta(weeks=1)
    following = following.rename(columns={name: NEXT_PREFIX + name for name in observed})
    following["next_known"] = True
    merged = table[["region_code", "_monday"]].merge(
        following, on=["region_code", "_monday"], how="left"
    )
    next_flags = merged.drop(columns=["region_code", "_monday"])
    next_flags = next_flags.astype("boolean").fillna(False).astype(bool)
    next_known = next_flags.pop("next_known")
    flags = flags.join(next_flags)

    names = flags.columns.to_numpy()
    values = flags.to_numpy()
    result = table[["region_code", "week", "season"]].copy()
    result["next_known"] = next_known.to_numpy()
    result["events"] = [list(names[row]) for row in values]
    return result.sort_values(["region_code", "week"]).reset_index(drop=True)


def event_names() -> list[str]:
    """Tous les événements possibles, dans l'ordre de la colonne « events »."""
    observed = [
        f"{name}_{change}"
        for name in ("sentinelles", "urgences", "sos")
        for change in ("hausse", "forte_hausse", "baisse")
    ]
    observed += ["urgences_0_4_eleve", "urgences_65_eleve"]
    observed += ["en_epidemie", "debut_epidemie", "voisine_en_epidemie"]
    return [*observed, *CALENDAR_EVENTS, *(NEXT_PREFIX + name for name in observed)]


def _thresholds(thresholds: dict[str, Any] | None) -> dict[str, float]:
    unknown = set(thresholds or {}) - set(DEFAULT_THRESHOLDS)
    if unknown:
        raise DataValidationError(f"Seuils inconnus : {', '.join(sorted(unknown))}")
    return {**DEFAULT_THRESHOLDS, **(thresholds or {})}


def _wide(obs: pd.DataFrame) -> pd.DataFrame:
    """Une ligne par région et semaine, une colonne par série utile."""
    import numpy as np

    series = {
        SENTINELLES: (SENTINELLES, "tous"),
        URGENCES: (URGENCES, "tous"),
        "urgences_0_4": (URGENCES, "0-4"),
        "urgences_65": (URGENCES, "65+"),
        SOS: (SOS, "tous"),
    }
    keys = ["region_code", "week"]
    table = obs[keys].drop_duplicates()
    for column, (indicator, age) in series.items():
        part = obs[(obs["indicator"] == indicator) & (obs["age_group"] == age)]
        part = part.groupby(keys, as_index=False)["value"].last()
        table = table.merge(part.rename(columns={"value": column}), on=keys, how="left")
        table[column] = table[column].astype(float)
    if table[[SENTINELLES, URGENCES]].isna().all().all():
        raise DataValidationError("Ni Sentinelles ni urgences dans les observations.")
    return table.replace([np.inf, -np.inf], np.nan)


def _previous_week(table: pd.DataFrame, column: str) -> pd.Series:
    """La valeur de « column » la semaine précédente (vide si cette semaine manque)."""
    import pandas as pd

    previous = table[["region_code", "_monday", column]].copy()
    previous["_monday"] = previous["_monday"] + pd.Timedelta(weeks=1)
    merged = table[["region_code", "_monday"]].merge(
        previous, on=["region_code", "_monday"], how="left"
    )
    return pd.Series(merged[column].to_numpy(), index=table.index)


def _epidemic_thresholds(table: pd.DataFrame, limits: dict[str, float]) -> pd.Series:
    """Pour chaque ligne : le seuil d'épidémie de sa région pour sa saison.

    C'est le quantile des valeurs Sentinelles de saison des saisons précédentes de la région
    (vide tant qu'il y en a moins de « min_saisons »).
    """
    import numpy as np
    import pandas as pd

    known = table.dropna(subset=[SENTINELLES])
    by_season = known.groupby(["region_code", "season"])[SENTINELLES].apply(list)
    seuils = {}
    for region, seasons in by_season.groupby(level="region_code"):
        history: list[float] = []
        count = 0
        for (_, name), values in seasons.sort_index().items():
            if count >= limits["min_saisons"]:
                seuils[(region, name)] = float(np.quantile(history, limits["quantile_epidemie"]))
            history.extend(values)
            count += 1
    keys = list(zip(table["region_code"], table["season"], strict=True))
    return pd.Series([seuils.get(key, np.nan) for key in keys], index=table.index)


def _neighbors_any(table: pd.DataFrame, flag: pd.Series) -> pd.Series:
    """Vrai si au moins une région voisine a « flag » la même semaine."""
    import pandas as pd

    links = pd.DataFrame(
        [(region, other) for region, others in neighbors().items() for other in others],
        columns=["region_code", "neighbor"],
    )
    values = table[["region_code", "week"]].assign(_flag=flag.to_numpy())
    values = values.rename(columns={"region_code": "neighbor"})
    hits = links.merge(values, on="neighbor").groupby(["region_code", "week"], as_index=False)
    hits = hits["_flag"].any()
    merged = table[["region_code", "week"]].merge(hits, on=["region_code", "week"], how="left")
    return pd.Series(merged["_flag"].fillna(False).astype(bool).to_numpy(), index=table.index)
