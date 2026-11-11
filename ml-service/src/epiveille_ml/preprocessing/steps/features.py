"""Création de variables. (Lot 2)"""

from __future__ import annotations

from typing import Any

from epiveille_ml.core.errors import NotImplementedYet
from epiveille_ml.core.registry import Param, register


@register(
    "preprocessing",
    "date_parts",
    "Éléments d'une date",
    description="Ajoute semaine, mois et saison.",
    params=(Param("column", "str", "", "Colonne de date"),),
)
def date_parts(**params: Any) -> Any:
    raise NotImplementedYet("Éléments d'une date", "lot 2")


@register(
    "preprocessing",
    "lags",
    "Valeurs précédentes",
    description="Ajoute les valeurs des semaines passées.",
    params=(
        Param("column", "str", "", "Colonne"),
        Param("lags", "str", "1,2,3", "Décalages (semaines)"),
        Param("group_by", "str", "region_code", "Grouper par"),
    ),
)
def lags(**params: Any) -> Any:
    raise NotImplementedYet("Valeurs précédentes", "lot 2")


@register(
    "preprocessing",
    "rolling_mean",
    "Moyenne glissante",
    description="Ajoute une moyenne sur plusieurs semaines.",
    params=(
        Param("column", "str", "", "Colonne"),
        Param("window", "int", 3, "Fenêtre (semaines)", min=2, max=52),
        Param("group_by", "str", "region_code", "Grouper par"),
    ),
)
def rolling_mean(**params: Any) -> Any:
    raise NotImplementedYet("Moyenne glissante", "lot 2")


@register(
    "preprocessing",
    "ratio",
    "Rapport entre colonnes",
    description="Ajoute numérateur / dénominateur.",
    params=(
        Param("numerator", "str", "", "Numérateur"),
        Param("denominator", "str", "", "Dénominateur"),
        Param("name", "str", "", "Nom de la nouvelle colonne"),
    ),
)
def ratio(**params: Any) -> Any:
    raise NotImplementedYet("Rapport entre colonnes", "lot 2")
