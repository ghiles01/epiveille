"""Registre des algorithmes : la liste unique de tout ce que la plateforme sait faire.

Ajouter un algorithme = écrire une fonction dans le bon module et la décorer avec
@register. Rien d'autre à toucher : l'API, le backend et l'interface la voient seuls.
Guide : docs/guides/04_ajouter_un_algorithme.md
"""

from __future__ import annotations

import importlib
import pkgutil
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Any, Literal

Family = Literal[
    "classification",
    "regression",
    "forecasting",
    "clustering",
    "rules",
    "anomalies",
    "preprocessing",
    "explain",
]
ParamType = Literal["int", "float", "str", "bool", "choice"]

# Paquets parcourus au démarrage pour trouver les @register.
DISCOVERED_PACKAGES = (
    "epiveille_ml.ml",
    "epiveille_ml.preprocessing.steps",
    "epiveille_ml.explain",
)


@dataclass(frozen=True)
class Param:
    """Un réglage d'algorithme, affiché comme un champ de formulaire dans l'interface."""

    name: str
    type: ParamType
    default: Any
    label: str
    min: float | None = None
    max: float | None = None
    choices: tuple[str, ...] = ()
    help: str = ""


@dataclass(frozen=True)
class AlgorithmInfo:
    """Ce que le registre sait d'un algorithme."""

    family: Family
    key: str
    label: str
    description: str
    params: tuple[Param, ...]
    implemented: bool
    factory: Callable[..., Any] = field(repr=False, compare=False)


_REGISTRY: dict[tuple[str, str], AlgorithmInfo] = {}
_loaded = False


def register(
    family: Family,
    key: str,
    label: str,
    *,
    description: str = "",
    params: Sequence[Param] = (),
    implemented: bool = False,
) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Déclare un algorithme. La fonction décorée reçoit les réglages et renvoie l'objet.

    implemented=False affiche l'algorithme comme « à venir » dans l'interface.
    Passez-le à True quand la fonction est codée et testée.
    """

    def decorator(factory: Callable[..., Any]) -> Callable[..., Any]:
        ident = (family, key)
        if ident in _REGISTRY:
            raise ValueError(f"Algorithme déjà enregistré : {family}/{key}")
        _REGISTRY[ident] = AlgorithmInfo(
            family, key, label, description, tuple(params), implemented, factory
        )
        return factory

    return decorator


def load_all() -> None:
    """Importe tous les modules des paquets découverts, pour exécuter leurs @register."""
    global _loaded
    if _loaded:
        return
    for package_name in DISCOVERED_PACKAGES:
        package = importlib.import_module(package_name)
        for module in pkgutil.walk_packages(package.__path__, prefix=f"{package_name}."):
            importlib.import_module(module.name)
    _loaded = True


def list_algorithms(family: Family | None = None) -> list[AlgorithmInfo]:
    """Tous les algorithmes, ou ceux d'une famille, triés par libellé."""
    load_all()
    infos = sorted(_REGISTRY.values(), key=lambda info: (info.family, info.label))
    return [info for info in infos if family is None or info.family == family]


def get(family: Family, key: str) -> AlgorithmInfo:
    """Un algorithme précis. Lève KeyError s'il n'existe pas."""
    load_all()
    try:
        return _REGISTRY[(family, key)]
    except KeyError:
        raise KeyError(f"Algorithme inconnu : {family}/{key}") from None


def create(family: Family, key: str, **params: Any) -> Any:
    """Fabrique l'algorithme, en complétant les réglages absents par leur valeur par défaut."""
    info = get(family, key)
    values = {param.name: param.default for param in info.params}
    unknown = set(params) - set(values)
    if unknown:
        raise ValueError(f"Réglages inconnus pour {family}/{key} : {sorted(unknown)}")
    values.update(params)
    return info.factory(**values)
