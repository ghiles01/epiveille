"""La veille de la semaine (veille/pipeline.py), avec de fausses étapes. (T18)"""

from __future__ import annotations

from datetime import date
from types import SimpleNamespace

import numpy as np
import pandas as pd

from epiveille_ml.veille import pipeline
from epiveille_ml.veille.collect import VeilleCollectResult
from epiveille_ml.veille.signals import SIGNAL_COLUMNS, empty_table

AS_OF = date(2026, 12, 21)
TITLES = [
    "Grippe : les urgences saturées en Bretagne",
    "Mois sans tabac : ouverture des inscriptions",
    "Vague de froid en Grand Est",
]


def collected(titles=TITLES, errors=None):
    signals = pd.DataFrame(
        [
            {
                "source": "franceinfo_sante",
                "kind": "actualite",
                "published_on": AS_OF,
                "title": title,
                "summary": "",
                "url": f"https://exemple.fr/{i}",
                "region_code": None,
            }
            for i, title in enumerate(titles)
        ],
        columns=SIGNAL_COLUMNS,
    )
    return VeilleCollectResult(
        AS_OF, signals if titles else empty_table(), {"franceinfo_sante": len(titles)}, errors or {}
    )


class FakeModel:
    """Un « BiLSTM » qui renvoie des probabilités fixées d'avance."""

    config = SimpleNamespace(threshold=0.5)

    def __init__(self, probabilities):
        self.probabilities = probabilities

    def predict_proba(self, texts):
        return np.array(self.probabilities[: len(texts)])


class Saved:
    def __init__(self):
        self.calls = []

    def __call__(self, signals, as_of, classifier):
        self.calls.append((signals, as_of, classifier))
        return len(signals)


def test_signals_are_classified_saved_and_summarised():
    saved = Saved()
    summary = pipeline.run_veille(
        AS_OF,
        collect=lambda as_of: collected(),
        train=lambda: (FakeModel([0.9, 0.1, 0.7]), "run-42"),
        save_signals=saved,
    )

    ((signals, as_of, classifier),) = saved.calls
    assert as_of == AS_OF
    assert classifier == "bilstm:run-42"
    assert signals["relevant"].tolist() == [True, False, True]
    assert summary["signals"] == 3
    assert summary["newSignals"] == 3
    assert summary["relevant"] == 2
    assert summary["classifier"] == "bilstm:run-42"
    assert [item["title"] for item in summary["topRelevant"]] == [TITLES[0], TITLES[2]]
    assert summary["bySource"] == {"franceinfo_sante": 3}


def test_without_mlflow_the_classifier_is_still_the_bilstm():
    saved = Saved()
    pipeline.run_veille(
        AS_OF,
        collect=lambda as_of: collected(),
        train=lambda: (FakeModel([0.9, 0.1, 0.7]), None),
        save_signals=saved,
    )
    assert saved.calls[0][2] == "bilstm"


def test_keyword_rule_takes_over_when_the_bilstm_fails():
    def broken_training():
        raise RuntimeError("PyTorch absent")

    saved = Saved()
    summary = pipeline.run_veille(
        AS_OF, collect=lambda as_of: collected(), train=broken_training, save_signals=saved
    )

    signals, _, classifier = saved.calls[0]
    assert classifier == pipeline.KEYWORDS
    assert signals["relevant"].tolist() == [True, False, True]
    assert summary["relevant"] == 2


def test_an_empty_week_is_not_an_error():
    summary = pipeline.run_veille(
        AS_OF,
        collect=lambda as_of: collected(titles=[], errors={"meteo": "réseau coupé"}),
        train=lambda: (FakeModel([]), "run-1"),
        save_signals=Saved(),
    )
    assert summary["signals"] == 0
    assert summary["relevant"] == 0
    assert summary["topRelevant"] == []
    assert summary["errors"] == {"meteo": "réseau coupé"}
