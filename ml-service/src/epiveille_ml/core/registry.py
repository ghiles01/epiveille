"""Registre des algorithmes : la liste unique de tout ce que la plateforme sait faire.

Ajouter un algorithme = écrire une fonction dans le bon module et la décorer avec
@register. Rien d'autre à toucher : l'API, le backend et l'interface la voient seuls.
Guide : docs/guides/04_ajouter_un_algorithme.md
"""

from __future__ import annotations

import importlib
import math
import pkgutil
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Literal

from epiveille_ml.core.errors import InvalidParamsError, UnknownAlgorithmError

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
    """Un algorithme précis. Lève UnknownAlgorithmError (une KeyError) s'il n'existe pas."""
    load_all()
    try:
        return _REGISTRY[(family, key)]
    except KeyError:
        raise UnknownAlgorithmError(f"Algorithme inconnu : {family}/{key}") from None


def resolve_params(family: Family, key: str, params: Mapping[str, Any]) -> dict[str, Any]:
    """Les réglages complets : valeurs reçues converties et vérifiées, défauts pour le reste.

    Les valeurs viennent souvent de l'interface (JSON) : "12" ou 12.0 deviennent 12 pour
    un réglage entier. Une valeur vide (None ou "") reprend la valeur par défaut.
    Lève InvalidParamsError (réponse 422) si un réglage est inconnu ou invalide.
    """
    info = get(family, key)
    by_name = {param.name: param for param in info.params}
    unknown = sorted(set(params) - set(by_name))
    if unknown:
        raise InvalidParamsError(f"Réglages inconnus pour {family}/{key} : {', '.join(unknown)}")
    values = {name: param.default for name, param in by_name.items()}
    for name, value in params.items():
        values[name] = coerce_param(by_name[name], value)
    return values


def create(family: Family, key: str, **params: Any) -> Any:
    """Fabrique l'algorithme avec ses réglages (voir resolve_params).

    Lève NotImplementedYet (réponse 501) si l'algorithme n'est pas encore codé.
    """
    info = get(family, key)
    return info.factory(**resolve_params(family, key, params))


def coerce_param(param: Param, value: Any) -> Any:
    """Convertit une valeur au type du réglage et vérifie ses bornes."""
    if value is None or value == "":
        return param.default
    if param.type == "choice":
        if str(value) not in param.choices:
            raise InvalidParamsError(f"« {param.label} » doit valoir : {', '.join(param.choices)}.")
        return str(value)
    try:
        converted = _CONVERTERS[param.type](value)
    except (TypeError, ValueError):
        raise InvalidParamsError(f"« {param.label} » : valeur invalide ({value!r}).") from None
    if param.type in ("int", "float"):
        if param.min is not None and converted < param.min:
            raise InvalidParamsError(f"« {param.label} » doit être au moins {param.min:g}.")
        if param.max is not None and converted > param.max:
            raise InvalidParamsError(f"« {param.label} » doit être au plus {param.max:g}.")
    return converted


def _to_int(value: Any) -> int:
    if isinstance(value, bool):
        raise TypeError("booléen")
    if isinstance(value, float):
        if not value.is_integer():
            raise ValueError("nombre à virgule")
        return int(value)
    return int(value)


def _to_float(value: Any) -> float:
    if isinstance(value, bool):
        raise TypeError("booléen")
    converted = float(value)
    if not math.isfinite(converted):
        raise ValueError("valeur infinie")
    return converted


def _to_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    text = str(value).strip().lower()
    if text in ("true", "1", "oui"):
        return True
    if text in ("false", "0", "non"):
        return False
    raise ValueError("booléen attendu")


_CONVERTERS: dict[str, Callable[[Any], Any]] = {
    "int": _to_int,
    "float": _to_float,
    "bool": _to_bool,
    "str": str,
}
