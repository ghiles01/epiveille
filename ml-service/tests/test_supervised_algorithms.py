"""Tous les algorithmes supervisés du registre (classifiers.py, regressors.py). (T7)

Chaque algorithme codé doit : s'entraîner sur un jeu de démonstration, prédire, et pouvoir
être sauvegardé au format skops avec les types autorisés de tracking.py (sinon MLflow ne
garde pas le modèle et on ne peut plus l'expliquer après un redémarrage).
"""

import pytest

from epiveille_ml.core import registry
from epiveille_ml.data import demo
from epiveille_ml.lifecycle.tracking import TRUSTED_SKOPS_TYPES

# Peu d'arbres : les tests restent rapides.
FAST = {"n_estimators": 20}
CASES = {
    "classification": ("demo:breast_cancer", "diagnostic"),
    "regression": ("demo:diabetes", "progression"),
}


def _supervised():
    registry.load_all()
    return [
        (info.family, info.key)
        for info in registry.list_algorithms()
        if info.family in CASES and info.implemented
    ]


def test_every_supervised_algorithm_is_coded():
    registry.load_all()
    missing = [
        f"{info.family}/{info.key}"
        for info in registry.list_algorithms()
        if info.family in CASES and not info.implemented
    ]
    assert missing == []


@pytest.mark.parametrize(("family", "key"), _supervised())
def test_algorithm_trains_predicts_and_saves(family, key):
    import skops.io as sio

    dataset, target = CASES[family]
    df = demo.load_demo(dataset)
    X, y = df.drop(columns=[target]), df[target]
    names = {param.name for param in registry.get(family, key).params}
    model = registry.create(family, key, **{k: v for k, v in FAST.items() if k in names})

    model.fit(X, y)
    predictions = model.predict(X.head(5))
    assert len(predictions) == 5
    if family == "classification":
        probabilities = model.predict_proba(X.head(5))
        assert probabilities.shape == (5, y.nunique())

    saved = sio.dumps(model)
    untrusted = set(sio.get_untrusted_types(data=saved)) - set(TRUSTED_SKOPS_TYPES)
    assert untrusted == set(), f"À ajouter (après vérification) à TRUSTED_SKOPS_TYPES : {untrusted}"
    reloaded = sio.loads(saved, trusted=TRUSTED_SKOPS_TYPES)
    assert list(reloaded.predict(X.head(5))) == list(predictions)
