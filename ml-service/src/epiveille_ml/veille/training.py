"""Entraînement du classifieur de veille sur le jeu étiqueté, suivi dans MLflow. (T18)

Le jeu étiqueté est reference/veille_signaux_etiquetes.csv (versionné dans Git) :
    title         le titre du signal
    label         1 = pertinent, 0 = non pertinent
    label_source  « mots-cles » (étiquette donnée par la règle), « relu » (corrigée à la main)
                  ou « meteo » (titres produits par veille/weather.py)
    source        flux d'origine

Comme le modèle de prévision (ml/forecasting/production.py), le classifieur est réentraîné à
chaque cycle de la semaine : quelques secondes sur CPU pour quelques centaines de titres, et
la graine fixe donne le même modèle tant que le jeu étiqueté ne change pas.

Lancement à la main (résultat dans MLflow, expérience « veille-classifieur ») :
    docker compose exec ml-service python -m epiveille_ml.veille.training
"""

from __future__ import annotations

import csv
import logging
import tempfile
from dataclasses import asdict
from pathlib import Path

from epiveille_ml.core.errors import DataValidationError
from epiveille_ml.lifecycle.tracking import log_run
from epiveille_ml.veille.classifier import ClassifierConfig, SignalClassifier, train_classifier

log = logging.getLogger(__name__)

# src/epiveille_ml/veille/ -> racine du dépôt (dans le conteneur : /reference).
LABELED_FILE = Path(__file__).resolve().parents[4] / "reference" / "veille_signaux_etiquetes.csv"
EXPERIMENT = "veille-classifieur"
MODEL_FILE = "classifieur_bilstm.pt"


def load_labeled(path: Path = LABELED_FILE) -> tuple[list[str], list[int]]:
    """Les titres et leurs étiquettes (0 ou 1)."""
    if not path.exists():
        raise DataValidationError(f"Jeu étiqueté introuvable : {path}")
    with path.open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    if not rows or not {"title", "label"} <= set(rows[0]):
        raise DataValidationError("Le jeu étiqueté doit avoir les colonnes title et label.")
    bad = [row["title"] for row in rows if row["label"] not in {"0", "1"}]
    if bad:
        raise DataValidationError(f"Étiquette autre que 0 ou 1 pour : {bad[0]}")
    return [row["title"] for row in rows], [int(row["label"]) for row in rows]


def train_and_log(
    path: Path = LABELED_FILE, config: ClassifierConfig | None = None
) -> tuple[SignalClassifier, str | None]:
    """Entraîne le BiLSTM, l'enregistre dans MLflow et renvoie (modèle, identifiant du run).

    L'identifiant vaut None si MLflow ne répond pas : le modèle reste utilisable.
    """
    texts, labels = load_labeled(path)
    model = train_classifier(texts, labels, config)
    log.info(
        "Classifieur de veille : F1 validation %.2f (règle par mots-clés : %.2f).",
        model.metrics["val_f1"],
        model.metrics["keywords_val_f1"],
    )
    with tempfile.TemporaryDirectory() as folder:
        model_path = model.save(Path(folder) / MODEL_FILE)
        run_id = log_run(
            EXPERIMENT,
            params={"model": "bilstm", **asdict(model.config)},
            metrics=model.metrics,
            tags={"dataset": path.name, "rows": str(len(texts)), "positives": str(sum(labels))},
            artifacts=[model_path],
        )
    return model, run_id


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    trained, run = train_and_log()
    for name, value in sorted(trained.metrics.items()):
        print(f"{name:28s} {value:.3f}")
    print("Run MLflow :", run)
