"""Semaines et saisons grippales.

Une saison va de la semaine 40 à la semaine 15 de l'année suivante, et se nomme par ses
deux années : la semaine 2026-S47 appartient à la saison « 2026-2027 ».
"""

from __future__ import annotations

from datetime import date, timedelta

SEASON_START_WEEK = 40
SEASON_END_WEEK = 15

# Saisons marquées comme atypiques : quasiment pas de grippe (mesures contre la COVID-19).
ATYPICAL_SEASONS = frozenset({"2020-2021"})


def monday(week: str) -> date:
    """Le lundi d'une semaine « AAAA-Sxx »."""
    year, number = week.split("-S")
    return date.fromisocalendar(int(year), int(number), 1)


def week_of(day: date) -> str:
    """La semaine « AAAA-Sxx » qui contient ce jour."""
    year, number, _ = day.isocalendar()
    return f"{year}-S{number:02d}"


def shift(week: str, weeks: int) -> str:
    """La semaine décalée de « weeks » semaines (négatif : dans le passé)."""
    return week_of(monday(week) + timedelta(weeks=weeks))


def season(week: str) -> str:
    """La saison d'une semaine. Les semaines 16 à 39 sont rattachées à la saison suivante."""
    year, number = (int(part) for part in week.split("-S"))
    start = year if number >= SEASON_START_WEEK else year - 1
    if SEASON_END_WEEK < number < SEASON_START_WEEK:
        start = year
    return f"{start}-{start + 1}"


def week_of_season(week: str) -> int:
    """Position dans la saison : 1 pour la semaine 40."""
    start = int(season(week)[:4])
    first = date.fromisocalendar(start, SEASON_START_WEEK, 1)
    return (monday(week) - first).days // 7 + 1


def in_season(week: str) -> bool:
    """Vrai entre la semaine 40 et la semaine 15 incluses."""
    number = int(week.split("-S")[1])
    return number >= SEASON_START_WEEK or number <= SEASON_END_WEEK
