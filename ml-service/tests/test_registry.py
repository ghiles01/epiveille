"""Registre des algorithmes : chargement, valeurs par défaut, conversion des réglages."""

import pytest

from epiveille_ml.core import registry
from epiveille_ml.core.errors import (
    InvalidParamsError,
    NotFoundError,
    NotImplementedYet,
)

ALGORITHMS = registry.list_algorithms()


def test_every_family_has_algorithms():
    families = {info.family for info in ALGORITHMS}
    for family in ("classification", "regression", "clustering", "rules", "preprocessing"):
        assert family in families


@pytest.mark.parametrize("info", ALGORITHMS, ids=lambda info: f"{info.family}/{info.key}")
def test_declared_defaults_are_valid(info):
    """Vérifie chaque @register : une valeur par défaut doit respecter ses propres règles.

    Ce test protège les ajouts de l'équipe : un défaut hors bornes ou absent des choix
    serait refusé dans l'interface.
    """
    assert info.label, "libellé vide"
    names = [param.name for param in info.params]
    assert len(names) == len(set(names)), "deux réglages ont le même nom"
    for param in info.params:
        if param.default is None:
            continue
        assert registry.coerce_param(param, param.default) == param.default, param.name


def test_create_fills_defaults():
    model = registry.create("classification", "random_forest")
    assert model.n_estimators == 200
    assert model.max_depth is None


@pytest.mark.parametrize(
    ("given", "expected"),
    [
        ("300", 300),  # texte venu d'un formulaire
        (12.0, 12),  # nombre entier écrit avec une virgule en JSON
        ("", 200),  # champ vidé : valeur par défaut
        (None, 200),
    ],
)
def test_int_param_is_converted(given, expected):
    values = registry.resolve_params("classification", "random_forest", {"n_estimators": given})
    assert values["n_estimators"] == expected


@pytest.mark.parametrize("given", [12.5, True, "beaucoup", 5, 5000])
def test_invalid_int_param_is_refused(given):
    with pytest.raises(InvalidParamsError):
        registry.resolve_params("classification", "random_forest", {"n_estimators": given})


def test_invalid_choice_lists_the_choices():
    with pytest.raises(InvalidParamsError, match="rbf, linear, poly"):
        registry.resolve_params("classification", "svm", {"kernel": "cubique"})


def test_unknown_param_is_refused():
    with pytest.raises(InvalidParamsError, match="profondeur"):
        registry.resolve_params("classification", "random_forest", {"profondeur": 3})


def test_unknown_algorithm_is_not_found_and_key_error():
    with pytest.raises(NotFoundError):
        registry.get("classification", "xgboost")
    with pytest.raises(KeyError):
        registry.get("classification", "xgboost")


def test_algorithm_not_coded_yet():
    with pytest.raises(NotImplementedYet, match="lot 2"):
        registry.create("classification", "svm")
