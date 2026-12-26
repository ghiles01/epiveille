"""Classifieur BiLSTM : un signal de veille est-il pertinent pour la grippe ? (T18)

Le modèle lit le titre du signal, mot par mot, et renvoie la probabilité qu'il soit pertinent.
On lit le titre seul : c'est la seule partie présente dans toutes les sources (le résumé de
Google Actualités, par exemple, ne contient qu'un lien).

Architecture (PyTorch, https://pytorch.org/docs/stable/generated/torch.nn.LSTM.html) :

    titre -> mots -> numéros (vocabulaire) -> embedding (vecteur par mot)
          -> LSTM bidirectionnel : lit la phrase de gauche à droite et de droite à gauche
          -> on garde le dernier état de chaque sens, mis bout à bout
          -> dropout -> couche linéaire -> une note (logit) -> sigmoïde = probabilité

Les phrases d'un lot n'ont pas la même longueur : elles sont complétées par des zéros
(<pad>) et « emballées » (pack_padded_sequence) pour que le LSTM ignore ces zéros.

Pertinent veut dire : le signal parle de la circulation ou du poids des infections
respiratoires de l'hiver (grippe, Covid-19, bronchiolite, VRS) en France métropolitaine, ou
d'un facteur qui les favorise (froid, vaccination en cours, tension des urgences).
Le jeu étiqueté et ses règles sont dans reference/veille_signaux_etiquetes.csv.

Une règle par mots-clés (keyword_label) sert de point de comparaison : le BiLSTM n'a d'intérêt
que s'il fait mieux qu'elle sur les titres de validation.
"""

from __future__ import annotations

import re
import unicodedata
from collections import Counter
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any

from epiveille_ml.core.errors import DataValidationError

if TYPE_CHECKING:
    import numpy as np
    import torch

PAD, UNK = "<pad>", "<unk>"
_WORD = re.compile(r"[a-z0-9]+")


def tokenize(text: str) -> list[str]:
    """Minuscules, sans accents, mots et nombres seulement : « Grippe : l'Île » donne
    ["grippe", "l", "ile"]."""
    text = unicodedata.normalize("NFKD", (text or "").lower())
    text = "".join(char for char in text if not unicodedata.combining(char))
    return _WORD.findall(text)


# --- Règle par mots-clés (point de comparaison) ------------------------------------------

_KEYWORDS = re.compile(
    r"grippe|grippal|bronchiolite|covid|\bvrs\b|virus respiratoire|infections? respiratoires?"
    r"|virus de l hiver|maladies de l hiver|gestes barrieres|epidemies? hivernales?"
    r"|vague de froid|froid|urgences?.{0,60}(sature|saturation|tension|deborde|affluence)"
    r"|(sature|saturation|tension|deborde|affluence).{0,60}urgences?|plan blanc|port du masque"
)
_ELSEWHERE = re.compile(
    r"vietnam|hanoi|chine|japon|belgique|canada|quebec|alberta|la reunion|algerie|suisse"
    r"|outre mer|canicule|chaleur"
)


def keyword_label(text: str) -> int:
    """1 si le titre cite un mot de la grippe ou de l'hiver, sans parler de l'étranger."""
    folded = " ".join(tokenize(text))
    return int(bool(_KEYWORDS.search(folded)) and not _ELSEWHERE.search(folded))


# --- Vocabulaire -------------------------------------------------------------------------


@dataclass
class Vocabulary:
    """Mot -> numéro. Le 0 est réservé au remplissage, le 1 aux mots inconnus."""

    words: list[str] = field(default_factory=lambda: [PAD, UNK])

    @classmethod
    def build(cls, texts: list[str], min_count: int = 1, max_size: int = 5000) -> Vocabulary:
        counts = Counter(word for text in texts for word in tokenize(text))
        kept = [word for word, n in counts.most_common(max_size) if n >= min_count]
        return cls([PAD, UNK, *sorted(kept)])

    def __post_init__(self) -> None:
        self._index = {word: i for i, word in enumerate(self.words)}

    def __len__(self) -> int:
        return len(self.words)

    def encode(self, text: str, max_len: int) -> list[int]:
        """Les numéros des mots, au plus max_len ; au moins un (<unk>) pour un titre vide."""
        ids = [self._index.get(word, 1) for word in tokenize(text)][:max_len]
        return ids or [1]


# --- Réseau ------------------------------------------------------------------------------


@dataclass(frozen=True)
class ClassifierConfig:
    """Les réglages du modèle et de son entraînement (enregistrés dans MLflow)."""

    embedding_dim: int = 64
    hidden_dim: int = 64
    dropout: float = 0.3
    max_len: int = 40  # mots lus par titre
    epochs: int = 30
    batch_size: int = 32
    learning_rate: float = 2e-3
    patience: int = 6  # arrêt si le F1 de validation ne progresse plus pendant 6 époques
    validation_fraction: float = 0.2
    threshold: float = 0.5  # probabilité à partir de laquelle un signal est pertinent
    seed: int = 42


def _build_network(vocab_size: int, config: ClassifierConfig) -> torch.nn.Module:
    import torch
    from torch import nn
    from torch.nn.utils.rnn import pack_padded_sequence

    class BiLSTMClassifier(nn.Module):
        def __init__(self) -> None:
            super().__init__()
            self.embedding = nn.Embedding(vocab_size, config.embedding_dim, padding_idx=0)
            self.lstm = nn.LSTM(
                config.embedding_dim, config.hidden_dim, batch_first=True, bidirectional=True
            )
            self.dropout = nn.Dropout(config.dropout)
            self.output = nn.Linear(2 * config.hidden_dim, 1)

        def forward(self, tokens: torch.Tensor, lengths: torch.Tensor) -> torch.Tensor:
            packed = pack_padded_sequence(
                self.embedding(tokens), lengths.cpu(), batch_first=True, enforce_sorted=False
            )
            _, (hidden, _) = self.lstm(packed)
            # hidden[-2] : dernier état de la lecture gauche -> droite ; hidden[-1] : l'inverse.
            both_directions = torch.cat([hidden[-2], hidden[-1]], dim=1)
            return self.output(self.dropout(both_directions)).squeeze(1)

    return BiLSTMClassifier()


def _batch(vocab: Vocabulary, texts: list[str], max_len: int):
    """Les titres en un tableau de numéros complété par des zéros, et leurs longueurs."""
    import torch

    encoded = [vocab.encode(text, max_len) for text in texts]
    lengths = torch.tensor([len(ids) for ids in encoded])
    tokens = torch.zeros(len(encoded), int(lengths.max()), dtype=torch.long)
    for row, ids in enumerate(encoded):
        tokens[row, : len(ids)] = torch.tensor(ids)
    return tokens, lengths


# --- Modèle entraîné ---------------------------------------------------------------------


@dataclass
class SignalClassifier:
    """Le BiLSTM entraîné, avec son vocabulaire et ses réglages."""

    network: Any
    vocab: Vocabulary
    config: ClassifierConfig
    metrics: dict[str, float] = field(default_factory=dict)

    def predict_proba(self, texts: list[str]) -> np.ndarray:
        """Probabilité d'être pertinent, pour chaque titre."""
        import numpy as np
        import torch

        if not texts:
            return np.zeros(0)
        self.network.eval()
        with torch.no_grad():
            tokens, lengths = _batch(self.vocab, list(texts), self.config.max_len)
            return torch.sigmoid(self.network(tokens, lengths)).numpy()

    def predict(self, texts: list[str]) -> np.ndarray:
        return (self.predict_proba(texts) >= self.config.threshold).astype(int)

    def save(self, path: Path) -> Path:
        """Enregistre poids, vocabulaire et réglages dans un seul fichier."""
        import torch

        path.parent.mkdir(parents=True, exist_ok=True)
        torch.save(
            {
                "state_dict": self.network.state_dict(),
                "words": self.vocab.words,
                "config": asdict(self.config),
                "metrics": self.metrics,
            },
            path,
        )
        return path

    @classmethod
    def load(cls, path: Path) -> SignalClassifier:
        """Relit un fichier écrit par save. weights_only : le fichier ne peut pas exécuter de
        code au chargement, contrairement à un pickle classique."""
        import torch

        content = torch.load(path, weights_only=True)
        vocab = Vocabulary(list(content["words"]))
        config = ClassifierConfig(**content["config"])
        network = _build_network(len(vocab), config)
        network.load_state_dict(content["state_dict"])
        network.eval()
        return cls(network, vocab, config, dict(content["metrics"]))


def _scores(truth, predicted) -> dict[str, float]:
    from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score

    return {
        "accuracy": float(accuracy_score(truth, predicted)),
        "precision": float(precision_score(truth, predicted, zero_division=0)),
        "recall": float(recall_score(truth, predicted, zero_division=0)),
        "f1": float(f1_score(truth, predicted, zero_division=0)),
    }


def train_classifier(
    texts: list[str], labels: list[int], config: ClassifierConfig | None = None
) -> SignalClassifier:
    """Entraîne le BiLSTM et garde la version qui a le meilleur F1 de validation.

    Les titres sont partagés en entraînement et validation en gardant la même part de
    pertinents dans les deux (stratify). Les pertinents étant minoritaires, leur erreur pèse
    plus lourd dans la perte (pos_weight = non pertinents / pertinents).

    metrics : scores de validation du BiLSTM (val_*) et de la règle par mots-clés
    (keywords_val_*), pour les comparer dans MLflow.
    """
    import numpy as np
    import torch
    from sklearn.model_selection import train_test_split

    config = config or ClassifierConfig()
    texts, labels = list(texts), [int(label) for label in labels]
    if len(texts) != len(labels):
        raise DataValidationError("Il faut autant d'étiquettes que de titres.")
    if set(labels) != {0, 1} or min(labels.count(0), labels.count(1)) < 2:
        raise DataValidationError(
            "Il faut au moins deux titres pertinents et deux non pertinents pour entraîner."
        )

    torch.manual_seed(config.seed)
    train_texts, val_texts, train_y, val_y = train_test_split(
        texts,
        labels,
        test_size=config.validation_fraction,
        stratify=labels,
        random_state=config.seed,
    )
    vocab = Vocabulary.build(train_texts)
    network = _build_network(len(vocab), config)
    positives = sum(train_y)
    loss_fn = torch.nn.BCEWithLogitsLoss(
        pos_weight=torch.tensor((len(train_y) - positives) / positives)
    )
    optimizer = torch.optim.Adam(network.parameters(), lr=config.learning_rate)
    model = SignalClassifier(network, vocab, config)

    generator = np.random.default_rng(config.seed)
    targets = torch.tensor(train_y, dtype=torch.float32)
    val_tokens, val_lengths = _batch(vocab, val_texts, config.max_len)
    val_targets = torch.tensor(val_y, dtype=torch.float32)
    # Meilleure époque : F1 de validation le plus haut ; à F1 égal, perte la plus basse
    # (le F1 plafonne vite sur un petit jeu, la perte continue de départager).
    best, best_state, best_epoch, waited = (-1.0, 0.0), None, 0, 0
    for epoch in range(1, config.epochs + 1):
        network.train()
        order = generator.permutation(len(train_texts))
        for start in range(0, len(order), config.batch_size):
            rows = order[start : start + config.batch_size]
            tokens, lengths = _batch(vocab, [train_texts[i] for i in rows], config.max_len)
            optimizer.zero_grad()
            loss = loss_fn(network(tokens, lengths), targets[rows])
            loss.backward()
            optimizer.step()

        network.eval()
        with torch.no_grad():
            val_loss = float(loss_fn(network(val_tokens, val_lengths), val_targets))
        score = (_scores(val_y, model.predict(val_texts))["f1"], -val_loss)
        if score > best:
            best, best_epoch, waited = score, epoch, 0
            best_state = {name: value.clone() for name, value in network.state_dict().items()}
        else:
            waited += 1
            if waited >= config.patience:
                break

    network.load_state_dict(best_state)
    network.eval()
    model.metrics = {
        **{
            f"val_{name}": value for name, value in _scores(val_y, model.predict(val_texts)).items()
        },
        **{
            f"keywords_val_{name}": value
            for name, value in _scores(val_y, [keyword_label(t) for t in val_texts]).items()
        },
        "best_epoch": float(best_epoch),
        "train_size": float(len(train_texts)),
        "val_size": float(len(val_texts)),
        "vocab_size": float(len(vocab)),
    }
    return model


__all__ = [
    "ClassifierConfig",
    "SignalClassifier",
    "Vocabulary",
    "keyword_label",
    "tokenize",
    "train_classifier",
]
