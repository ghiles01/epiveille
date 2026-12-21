"""Profil, statistiques et avertissements d'une version de jeu de données."""

from typing import Literal

from epiveille_ml.api.schemas.common import ApiModel


class ColumnProfileOut(ApiModel):
    """Type et qualité des valeurs d'une colonne."""

    name: str
    type: Literal["number", "category", "boolean", "date", "text"]
    missing_count: int
    missing_percentage: float
    unique_count: int
    duplicate_count: int


class DatasetProfileOut(ApiModel):
    """Dimensions et qualité du tableau, avec le détail par colonne."""

    row_count: int
    column_count: int
    missing_count: int
    missing_percentage: float
    duplicate_rows: int
    columns: list[ColumnProfileOut]


class NumericStatisticsOut(ApiModel):
    """Statistiques numériques, avec null pour les mesures indéfinies."""

    type: Literal["number"]
    count: int
    mean: float | None
    median: float | None
    q1: float | None
    q3: float | None
    min: float | None
    max: float | None
    std: float | None


class FrequencyOut(ApiModel):
    """Effectif et pourcentage parmi les observations renseignées."""

    value: str
    count: int
    percentage: float


class CategoricalStatisticsOut(ApiModel):
    """Modes et fréquences d'une colonne catégorielle ou booléenne."""

    type: Literal["category", "boolean"]
    count: int
    mode: list[str]
    frequencies: list[FrequencyOut]


class WarningOut(ApiModel):
    """Avertissement de qualité indépendant du choix d'une cible."""

    type: Literal["constant", "highMissing", "duplicate"]
    column: str
    message: str
    percentage: float | None = None
    duplicate_of: str | None = None


class ProfileOut(ApiModel):
    """Résultats de l'exploration d'une version du jeu de données."""

    profile: DatasetProfileOut
    statistics: dict[str, NumericStatisticsOut | CategoricalStatisticsOut]
    warnings: list[WarningOut]
