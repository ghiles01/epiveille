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


type ChartKind = Literal["histogram", "boxplot", "scatter", "bar", "timeseries", "map"]
type CorrelationMethod = Literal["pearson", "spearman"]


class HistogramBinOut(ApiModel):
    """Bornes et effectif d'un intervalle."""

    lower: float
    upper: float
    count: int


class BoxplotDataOut(ApiModel):
    """Quartiles, écart interquartile, moustaches et valeurs atypiques."""

    q1: float
    median: float
    q3: float
    iqr: float
    lower_whisker: float
    upper_whisker: float
    outliers: list[float]


class ScatterPointOut(ApiModel):
    x: float
    y: float


class BarOut(ApiModel):
    label: str
    count: int
    percentage: float


class TimePointOut(ApiModel):
    x: str
    y: float


class RegionValueOut(ApiModel):
    region_code: str
    value: float


class ChartAxesOut(ApiModel):
    """Colonnes utilisées pour tracer le graphique."""

    x: str
    y: str | None


class HistogramOut(ChartAxesOut):
    kind: Literal["histogram"]
    data: list[HistogramBinOut]


class BoxplotOut(ChartAxesOut):
    kind: Literal["boxplot"]
    data: BoxplotDataOut


class ScatterOut(ChartAxesOut):
    kind: Literal["scatter"]
    data: list[ScatterPointOut]


class BarChartOut(ChartAxesOut):
    kind: Literal["bar"]
    data: list[BarOut]


class TimeSeriesOut(ChartAxesOut):
    kind: Literal["timeseries"]
    data: list[TimePointOut]


class MapOut(ChartAxesOut):
    kind: Literal["map"]
    data: list[RegionValueOut]


type ChartOut = HistogramOut | BoxplotOut | ScatterOut | BarChartOut | TimeSeriesOut | MapOut


class CorrelationMatrixOut(ApiModel):
    """Coefficients et effectifs communs dans l'ordre des colonnes numériques."""

    method: CorrelationMethod
    columns: list[str]
    matrix: list[list[float | None]]
    counts: list[list[int]]


class TargetCorrelationsOut(ApiModel):
    """Corrélations de Pearson définies avec la cible numérique."""

    target: str
    method: Literal["pearson"]
    correlations: dict[str, float]
