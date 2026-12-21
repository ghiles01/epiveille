"""La veille de la semaine : collecter, classer, enregistrer. (T18)

Appelée par le cycle du lundi (flows/weekly.py, étape « veille »). Lancement à la main :
    docker compose exec ml-service python -m epiveille_ml.veille.pipeline

Le classifieur est le BiLSTM, réentraîné à chaque fois sur le jeu étiqueté (veille/training.py).
S'il ne peut pas être entraîné, la règle par mots-clés prend le relais : la liste de la semaine
est toujours produite, et la colonne « classifier » de ml.signals dit qui a classé.

Toute la logique est dans run_veille(), une fonction ordinaire : les tests l'appellent avec de
fausses étapes, sans réseau ni base.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import date
from typing import TYPE_CHECKING, Any

from epiveille_ml.core import clock
from epiveille_ml.veille.classifier import keyword_label
from epiveille_ml.veille.collect import VeilleCollectResult, collect_signals

if TYPE_CHECKING:
    import pandas as pd

    from epiveille_ml.veille.classifier import SignalClassifier

log = logging.getLogger(__name__)

KEYWORDS = "mots-cles"
TOP_SIGNALS = 5  # titres pertinents repris dans le résumé envoyé au backend


def train_bilstm() -> tuple[SignalClassifier, str | None]:
    from epiveille_ml.veille.training import train_and_log

    return train_and_log()


def save(signals: pd.DataFrame, as_of: date, classifier: str) -> int:
    """Enregistre les signaux classés dans la vraie base et valide."""
    from epiveille_ml.db.repositories.signals import save_signals
    from epiveille_ml.db.session import SessionLocal

    with SessionLocal() as session:
        count = save_signals(session, signals, as_of=as_of, classifier=classifier)
        session.commit()
        return count


def classify(
    signals: pd.DataFrame, train: Callable[[], tuple[Any, str | None]] = train_bilstm
) -> tuple[pd.DataFrame, str]:
    """Ajoute probability et relevant aux signaux. Renvoie (signaux, nom du classifieur)."""
    signals = signals.copy()
    titles = signals["title"].tolist()
    try:
        model, run_id = train()
        signals["probability"] = model.predict_proba(titles) if titles else []
        signals["relevant"] = signals["probability"] >= model.config.threshold
        name = f"bilstm:{run_id}" if run_id else "bilstm"
    except Exception as error:  # le classement ne doit jamais bloquer la veille
        log.warning("BiLSTM indisponible (%s) : classement par mots-clés.", error)
        labels = [keyword_label(title) for title in titles]
        signals["probability"] = [float(label) for label in labels]
        signals["relevant"] = [bool(label) for label in labels]
        name = KEYWORDS
    return signals, name


def run_veille(
    as_of: date | None = None,
    *,
    collect: Callable[[date], VeilleCollectResult] = collect_signals,
    train: Callable[[], tuple[Any, str | None]] = train_bilstm,
    save_signals: Callable[[pd.DataFrame, date, str], int] = save,
) -> dict[str, Any]:
    """La veille d'une date. Renvoie un résumé (clés en camelCase, comme le cycle)."""
    as_of = as_of or clock.today()
    collected = collect(as_of)
    signals, classifier = classify(collected.signals, train)
    new = save_signals(signals, as_of, classifier)

    relevant = signals[signals["relevant"].astype(bool)]
    top = relevant.sort_values("probability", ascending=False).head(TOP_SIGNALS)
    summary = {
        "asOf": as_of.isoformat(),
        "classifier": classifier,
        "signals": len(signals),
        "newSignals": new,
        "relevant": len(relevant),
        "bySource": collected.counts,
        "errors": collected.errors,
        "topRelevant": [
            {
                "title": row["title"],
                "url": row["url"],
                "probability": round(float(row["probability"]), 3),
            }
            for row in top.to_dict(orient="records")
        ],
    }
    log.info(
        "Veille au %s : %s signaux (%s nouveaux), %s pertinents, classés par %s.",
        as_of,
        summary["signals"],
        new,
        summary["relevant"],
        classifier,
    )
    return summary


if __name__ == "__main__":
    import json

    logging.basicConfig(level=logging.INFO)
    print(json.dumps(run_veille(), ensure_ascii=False, indent=2))
