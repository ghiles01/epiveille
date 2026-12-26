"""Classifieur BiLSTM des signaux de veille (veille/classifier.py, veille/training.py). (T18)

Les petits tests entraînent sur quelques titres inventés (une ou deux secondes) ; le test
marqué slow entraîne sur le vrai jeu étiqueté et vérifie qu'il bat la règle par mots-clés.
"""

from pathlib import Path

import numpy as np
import pytest

from epiveille_ml.core.errors import DataValidationError
from epiveille_ml.veille import training
from epiveille_ml.veille.classifier import (
    ClassifierConfig,
    SignalClassifier,
    Vocabulary,
    keyword_label,
    tokenize,
    train_classifier,
)

POSITIVE = [
    "Grippe : l'épidémie progresse en Bretagne",
    "Les urgences saturées par la grippe à Lille",
    "Bronchiolite : phase épidémique en Normandie",
    "Covid et grippe : les hôpitaux sous tension",
    "Vague de froid en Grand Est",
    "La grippe gagne toute la France avant Noël",
    "Épidémie de grippe : le pic attendu cette semaine",
    "Virus de l'hiver : la grippe circule fortement",
] * 3
NEGATIVE = [
    "Cancer du sein : un nouveau traitement remboursé",
    "Mois sans tabac : ouverture des inscriptions",
    "Sport santé : une nouvelle maison inaugurée",
    "Nutrition : manger cinq fruits par jour",
    "Sommeil : les écrans perturbent les adolescents",
    "Alcool et grossesse : les idées reçues",
    "Santé mentale des jeunes : un plan régional",
    "Pollution de l'air : les particules fines",
] * 3
SMALL = ClassifierConfig(embedding_dim=16, hidden_dim=16, epochs=25, patience=25, batch_size=8)


@pytest.fixture(scope="module")
def small_model() -> SignalClassifier:
    return train_classifier(POSITIVE + NEGATIVE, [1] * len(POSITIVE) + [0] * len(NEGATIVE), SMALL)


def test_tokenize_folds_accents_and_punctuation():
    assert tokenize("Grippe : l'Île-de-France, 2026 !") == [
        "grippe",
        "l",
        "ile",
        "de",
        "france",
        "2026",
    ]
    assert tokenize(None) == []


@pytest.mark.parametrize(
    ("title", "expected"),
    [
        ("Grippe : tout l'Hexagone est en épidémie", 1),
        ("Les urgences de Chartres confrontées à une saturation", 1),
        ("Vague de froid en Occitanie", 1),
        ("L'épidémie de grippe progresse à La Réunion", 0),  # outre-mer
        ("Une vague de froid frappe la Chine et le Japon", 0),  # étranger
        ("Canicule : les urgences sous tension", 0),  # chaleur, pas l'hiver
        ("Mois sans tabac 2026 : le défi est lancé", 0),
    ],
)
def test_keyword_label(title, expected):
    assert keyword_label(title) == expected


def test_vocabulary_reserves_padding_and_unknown():
    vocab = Vocabulary.build(["grippe en hausse", "grippe en baisse"])
    assert vocab.words[:2] == ["<pad>", "<unk>"]
    assert vocab.encode("grippe inconnue", max_len=10)[1] == 1  # mot inconnu
    assert vocab.encode("", max_len=10) == [1]  # jamais de titre vide
    assert len(vocab.encode("grippe " * 50, max_len=5)) == 5


def test_small_model_separates_the_two_classes(small_model):
    proba = small_model.predict_proba(
        # Des titres proches de l'entraînement : 48 titres ne suffisent pas à généraliser.
        ["Grippe : l'épidémie progresse en Normandie", "Cancer : un nouveau traitement"]
    )
    assert proba[0] > 0.5 > proba[1]
    assert small_model.metrics["val_f1"] == pytest.approx(1.0)
    assert {"keywords_val_f1", "best_epoch", "vocab_size"} <= set(small_model.metrics)


def test_predict_on_nothing_gives_nothing(small_model):
    assert small_model.predict([]).shape == (0,)


def test_save_and_load_give_the_same_probabilities(small_model, tmp_path: Path):
    titles = ["Grippe en Bretagne", "Sport santé à Lyon", "mot jamais vu"]
    path = small_model.save(tmp_path / "modele.pt")

    loaded = SignalClassifier.load(path)

    np.testing.assert_allclose(loaded.predict_proba(titles), small_model.predict_proba(titles))
    assert loaded.config == small_model.config
    assert loaded.metrics == small_model.metrics


def test_training_is_reproducible():
    texts, labels = POSITIVE + NEGATIVE, [1] * len(POSITIVE) + [0] * len(NEGATIVE)
    config = ClassifierConfig(embedding_dim=8, hidden_dim=8, epochs=3, patience=3)
    first = train_classifier(texts, labels, config).predict_proba(texts)
    second = train_classifier(texts, labels, config).predict_proba(texts)
    np.testing.assert_allclose(first, second)


def test_training_needs_both_classes():
    with pytest.raises(DataValidationError, match="deux titres pertinents"):
        train_classifier(["a", "b", "c"], [1, 1, 1])
    with pytest.raises(DataValidationError, match="autant"):
        train_classifier(["a", "b"], [1])


# --- Jeu étiqueté et suivi MLflow --------------------------------------------------------


def test_labeled_file_is_usable():
    texts, labels = training.load_labeled()
    assert len(texts) >= 250
    assert set(labels) == {0, 1}
    assert len(set(texts)) == len(texts)  # pas de titre en double


def test_labeled_file_errors(tmp_path: Path):
    with pytest.raises(DataValidationError, match="introuvable"):
        training.load_labeled(tmp_path / "absent.csv")
    bad = tmp_path / "bad.csv"
    bad.write_text("title,label\nGrippe,oui\n", encoding="utf-8")
    with pytest.raises(DataValidationError, match="0 ou 1"):
        training.load_labeled(bad)


def test_train_and_log_sends_params_metrics_and_model_file(monkeypatch, tmp_path: Path):
    calls = []

    def fake_log_run(experiment, **kwargs):
        # Le fichier du modèle n'existe que pendant l'appel : on vérifie qu'il est lisible.
        loaded = SignalClassifier.load(kwargs["artifacts"][0])
        calls.append({"experiment": experiment, "loaded": loaded, **kwargs})
        return "run-test"

    monkeypatch.setattr(training, "log_run", fake_log_run)
    labeled = tmp_path / "etiquettes.csv"
    rows = [f"{t},1" for t in POSITIVE[:8]] + [f"{t},0" for t in NEGATIVE[:8]]
    labeled.write_text("title,label\n" + "\n".join(rows) + "\n", encoding="utf-8")

    model, run_id = training.train_and_log(labeled, ClassifierConfig(epochs=2, patience=2))

    assert run_id == "run-test"
    (call,) = calls
    assert call["experiment"] == training.EXPERIMENT
    assert call["params"]["model"] == "bilstm"
    assert call["metrics"] == model.metrics
    assert call["artifacts"][0].name == training.MODEL_FILE


@pytest.mark.slow
def test_bilstm_on_the_real_labeled_file_is_close_to_the_keyword_rule():
    # Les étiquettes viennent surtout de la règle par mots-clés : elle est presque parfaite
    # par construction. On vérifie que le BiLSTM la suit de près sans connaître la liste.
    texts, labels = training.load_labeled()
    model = train_classifier(texts, labels)
    assert model.metrics["val_f1"] >= 0.8
    assert model.metrics["val_f1"] >= model.metrics["keywords_val_f1"] - 0.1
