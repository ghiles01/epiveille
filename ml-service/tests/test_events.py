"""Table des événements (data/epidemic/events.py)."""

from datetime import date

import pandas as pd
import pytest

from epiveille_ml.core.errors import DataValidationError
from epiveille_ml.data.epidemic import calendar
from epiveille_ml.data.epidemic.events import build_events, event_names

COLUMNS = ["region_code", "week", "indicator", "age_group", "value"]


def season_weeks(start_year: int, count: int = 28) -> list[str]:
    return [calendar.shift(f"{start_year}-S40", i) for i in range(count)]


def history(regions=("84", "11"), seasons=(2019, 2020, 2021), level=10.0):
    """Des saisons calmes : Sentinelles constant à « level »."""
    return [
        (region, week, "sentinelles_inc100", "tous", level)
        for region in regions
        for year in seasons
        for week in season_weeks(year)
    ]


def frame(rows):
    return pd.DataFrame(rows, columns=COLUMNS)


def events_of(table, region, week):
    row = table[(table["region_code"] == region) & (table["week"] == week)]
    assert len(row) == 1, f"{region} {week} absente"
    return set(row.iloc[0]["events"])


def test_week_over_week_changes():
    rows = [
        ("84", "2023-S45", "sentinelles_inc100", "tous", 100.0),
        ("84", "2023-S46", "sentinelles_inc100", "tous", 130.0),  # +30 % : hausse
        ("84", "2023-S47", "sentinelles_inc100", "tous", 200.0),  # +54 % : forte hausse
        ("84", "2023-S48", "sentinelles_inc100", "tous", 150.0),  # -25 % : baisse
        ("84", "2023-S49", "sentinelles_inc100", "tous", 140.0),  # -7 % : rien
    ]
    table = build_events(frame(rows), date(2024, 6, 1))

    assert "sentinelles_hausse" not in events_of(table, "84", "2023-S45")  # pas de semaine avant
    assert {"sentinelles_hausse"} <= events_of(table, "84", "2023-S46")
    assert "sentinelles_forte_hausse" not in events_of(table, "84", "2023-S46")
    assert {"sentinelles_hausse", "sentinelles_forte_hausse"} <= events_of(table, "84", "2023-S47")
    assert "sentinelles_baisse" in events_of(table, "84", "2023-S48")
    assert not {e for e in events_of(table, "84", "2023-S49") if e.startswith("sentinelles")}


def test_no_change_across_a_missing_week_or_from_zero():
    rows = [
        ("84", "2023-S45", "sentinelles_inc100", "tous", 100.0),
        ("84", "2023-S47", "sentinelles_inc100", "tous", 300.0),  # S46 manque
        ("11", "2023-S45", "sentinelles_inc100", "tous", 0.0),
        ("11", "2023-S46", "sentinelles_inc100", "tous", 50.0),  # depuis zéro
    ]
    table = build_events(frame(rows), date(2024, 6, 1))
    assert "sentinelles_hausse" not in events_of(table, "84", "2023-S47")
    assert "sentinelles_hausse" not in events_of(table, "11", "2023-S46")


def test_age_events():
    rows = [
        ("84", "2023-S50", "urgences_taux", "tous", 100.0),
        ("84", "2023-S50", "urgences_taux", "0-4", 250.0),
        ("84", "2023-S50", "urgences_taux", "65+", 120.0),
        ("11", "2023-S50", "urgences_taux", "tous", 100.0),
        ("11", "2023-S50", "urgences_taux", "0-4", 150.0),
        ("11", "2023-S50", "urgences_taux", "65+", 80.0),
    ]
    table = build_events(frame(rows), date(2024, 6, 1))
    assert {"urgences_0_4_eleve", "urgences_65_eleve"} <= events_of(table, "84", "2023-S50")
    assert not {"urgences_0_4_eleve", "urgences_65_eleve"} & events_of(table, "11", "2023-S50")


def test_epidemic_threshold_uses_only_previous_seasons():
    rows = history()
    # Saison 2022-2023 : Sentinelles monte à 50 en S50 pour la région 84 seulement.
    for week in season_weeks(2022):
        rows.append(("84", week, "sentinelles_inc100", "tous", 50.0 if week >= "2022-S50" else 10))
        rows.append(("11", week, "sentinelles_inc100", "tous", 10.0))
    table = build_events(frame(rows), date(2023, 6, 1))

    # Trois saisons calmes avant 2022-2023 : seuil = 10. Les saisons d'avant n'ont pas de seuil.
    assert "en_epidemie" not in events_of(table, "84", "2021-S50")
    assert "en_epidemie" in events_of(table, "84", "2022-S45")  # 10 >= seuil 10
    assert {"en_epidemie", "debut_epidemie"} & events_of(table, "84", "2022-S50") == {"en_epidemie"}


def test_start_of_epidemic_and_neighbors():
    rows = history(level=10.0)
    for week in season_weeks(2022):
        value = 40.0 if week >= "2022-S50" else 5.0
        rows.append(("84", week, "sentinelles_inc100", "tous", value))
        rows.append(("11", week, "sentinelles_inc100", "tous", 5.0))
    table = build_events(frame(rows), date(2023, 6, 1))

    assert "en_epidemie" not in events_of(table, "84", "2022-S49")
    assert {"en_epidemie", "debut_epidemie"} <= events_of(table, "84", "2022-S50")
    assert "debut_epidemie" not in events_of(table, "84", "2022-S51")
    # L'Auvergne-Rhône-Alpes (84) est voisine de la Bourgogne-Franche-Comté (27), pas de l'IDF (11).
    assert "voisine_en_epidemie" not in events_of(table, "11", "2022-S50")
    assert "voisine_en_epidemie" not in events_of(table, "84", "2022-S50")


def test_neighbor_in_epidemic():
    rows = history(regions=("84", "27"), level=10.0)
    for week in season_weeks(2022):
        rows.append(("84", week, "sentinelles_inc100", "tous", 40.0))
        rows.append(("27", week, "sentinelles_inc100", "tous", 5.0))
    table = build_events(frame(rows), date(2023, 6, 1))
    assert "voisine_en_epidemie" in events_of(table, "27", "2022-S50")
    assert "voisine_en_epidemie" not in events_of(table, "84", "2022-S50")


def test_calendar_events():
    weeks = ["2023-S40", "2023-S48", "2023-S52", "2024-S02", "2024-S10"]
    rows = [("84", w, "sentinelles_inc100", "tous", 10.0) for w in weeks]
    table = build_events(frame(rows), date(2024, 6, 1))
    assert "debut_saison" in events_of(table, "84", "2023-S40")
    assert "debut_saison" not in events_of(table, "84", "2023-S48")  # 9e semaine
    assert "fin_decembre" in events_of(table, "84", "2023-S52")
    assert "janvier" in events_of(table, "84", "2024-S02")
    assert "fin_saison" in events_of(table, "84", "2024-S10")  # 23e semaine


def test_next_week_events_and_no_future():
    rows = [
        ("84", "2023-S45", "sentinelles_inc100", "tous", 100.0),
        ("84", "2023-S46", "sentinelles_inc100", "tous", 200.0),
        ("84", "2023-S47", "sentinelles_inc100", "tous", 400.0),
    ]
    # Au 2023-11-15 (semaine 46), la semaine 47 n'est pas encore connue.
    table = build_events(frame(rows), date(2023, 11, 15))
    assert list(table["week"]) == ["2023-S45", "2023-S46"]
    assert list(table["next_known"]) == [True, False]
    assert "suivante_sentinelles_forte_hausse" in events_of(table, "84", "2023-S45")
    assert not {e for e in events_of(table, "84", "2023-S46") if e.startswith("suivante_")}
    # Le calendrier n'est jamais repris en conséquence.
    assert not any(e.startswith("suivante_debut_saison") for e in event_names())


def test_off_season_weeks_are_dropped_and_columns():
    rows = [
        ("84", "2023-S20", "sentinelles_inc100", "tous", 10.0),
        ("84", "2023-S41", "sentinelles_inc100", "tous", 10.0),
    ]
    table = build_events(frame(rows), date(2024, 6, 1))
    assert list(table.columns) == ["region_code", "week", "season", "next_known", "events"]
    assert list(table["week"]) == ["2023-S41"]
    assert table.iloc[0]["season"] == "2023-2024"
    assert set(table.iloc[0]["events"]) <= set(event_names())


def test_thresholds_can_be_changed():
    rows = [
        ("84", "2023-S45", "sentinelles_inc100", "tous", 100.0),
        ("84", "2023-S46", "sentinelles_inc100", "tous", 110.0),
    ]
    assert "sentinelles_hausse" not in events_of(
        build_events(frame(rows), date(2024, 6, 1)), "84", "2023-S46"
    )
    changed = build_events(frame(rows), date(2024, 6, 1), thresholds={"hausse": 1.05})
    assert "sentinelles_hausse" in events_of(changed, "84", "2023-S46")
    with pytest.raises(DataValidationError):
        build_events(frame(rows), date(2024, 6, 1), thresholds={"inconnu": 1})


def test_errors():
    with pytest.raises(DataValidationError):
        build_events(frame([]), date(2024, 6, 1))
    rows = [("84", "2023-S45", "hospit_taux", "tous", 1.0)]
    with pytest.raises(DataValidationError):
        build_events(frame(rows), date(2024, 6, 1))
