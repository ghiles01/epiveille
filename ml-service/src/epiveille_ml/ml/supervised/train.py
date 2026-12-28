"""Entraînement supervisé de bout en bout : l'exemple complet de l'étape 7.

    jeu de données -> séparation -> recette (T6) -> algorithme du registre -> mesures -> MLflow

La recette de prétraitement est apprise sur la partie entraînement SEULEMENT, puis
appliquée telle quelle à la partie test : rien du test ne fuit dans l'apprentissage.
Le modèle et ses données sont gardés (store.py) pour l'expliquer ensuite (POST /explain).

La fonction est générique : tout algorithme de classification ou de régression marqué
implemented=True dans le registre fonctionne ici sans rien changer.

Elle est synchrone (la requête attend la fin du calcul), ce qui suffit pour de petits jeux.
Pour les gros jeux et le mode automatique, le lot 2 la fera tourner dans le flow Prefect
« analysis-job » (flows/analysis_job.py), sans la modifier.
"""

from __future__ import annotations

import json
import time
import uuid
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Literal

from epiveille_ml.core import registry
from epiveille_ml.core.errors import DataValidationError
from epiveille_ml.data.loader import load_dataset
from epiveille_ml.lifecycle.registry import register_model
from epiveille_ml.lifecycle.tracking import log_run
from epiveille_ml.ml.supervised import store
from epiveille_ml.ml.supervised.evaluation import (
    Evaluation,
    classification_metrics,
    regression_metrics,
)
from epiveille_ml.preprocessing.recipe import Recipe
from epiveille_ml.preprocessing.splitting import split

if TYPE_CHECKING:
    import pandas as pd

Task = Literal["classification", "regression"]

MAX_CLASSES = 50
TOP_FEATURES = 10


@dataclass
class TrainingOutcome:
    family: Task
    algorithm: str
    dataset: str
    target: str
    train_rows: int
    test_rows: int
    evaluation: Evaluation
    experiment: str
    run_id: str | None
    duration_seconds: float
    # (colonne, importance), de la plus importante à la moins importante.
    feature_importances: list[tuple[str, float]] = field(default_factory=list)
    # Identifiant à donner à POST /explain : le run MLflow, ou "local-…" sans MLflow.
    model_id: str = ""
    recipe_steps: int = 0


@dataclass
class PreparedData:
    """Les deux parties, après la recette (ce que le modèle voit)."""

    X_train: pd.DataFrame
    y_train: pd.Series
    X_test: pd.DataFrame
    y_test: pd.Series
    split_method: str


def prepare_data(
    family: Task,
    dataset: str,
    target: str,
    recipe: dict[str, Any] | None = None,
    test_size: float = 0.25,
    seed: int = 42,
) -> PreparedData:
    """Charge, vérifie, sépare, puis applique la recette. Utilisé aussi pour recharger
    un modèle depuis MLflow : mêmes réglages, mêmes données."""
    df = load_dataset(dataset)
    if target not in df.columns:
        raise DataValidationError(f"Colonne cible introuvable : {target}")
    _check_target(df[target], family)

    method = "stratified" if family == "classification" else "random"
    train_df, test_df = split(df, target, method=method, test_size=test_size, seed=seed)
    if recipe and recipe.get("steps"):
        steps = Recipe.from_dict(recipe)
        train_df = steps.fit_resample(train_df)
        test_df = steps.transform(test_df)
        if target not in train_df.columns or target not in test_df.columns:
            raise DataValidationError(
                f"La recette a supprimé la colonne cible {target} : retirez-la des étapes."
            )
    X_train, y_train = train_df.drop(columns=[target]), train_df[target]
    X_test, y_test = test_df.drop(columns=[target]), test_df[target]
    _check_features(X_train, with_recipe=bool(recipe and recipe.get("steps")))
    if y_train.isna().any() or y_test.isna().any():
        raise DataValidationError("Après la recette, la colonne cible a des valeurs manquantes.")
    return PreparedData(X_train, y_train, X_test, y_test, method)


def train(
    family: Task,
    algorithm: str,
    dataset: str,
    target: str,
    params: dict[str, Any] | None = None,
    test_size: float = 0.25,
    seed: int = 42,
    requested_by: str | None = None,
    recipe: dict[str, Any] | None = None,
) -> TrainingOutcome:
    """Entraîne, mesure sur la partie test et enregistre le run dans MLflow.

    recipe : {"steps": [{"key": ..., "params": {...}}]}, la recette construite en T6.
    """
    started = time.perf_counter()
    if family not in ("classification", "regression"):
        raise DataValidationError(f"Famille non supervisée : {family}")

    # 1. L'algorithme d'abord : s'il n'est pas codé (501) ou mal réglé (422), on s'arrête
    #    avant de charger les données.
    values = registry.resolve_params(family, algorithm, params or {})
    model = registry.create(family, algorithm, **values)

    # 2 et 3. Les données, séparées, puis la recette apprise sur l'entraînement seul.
    recipe = recipe if recipe and recipe.get("steps") else None
    data = prepare_data(family, dataset, target, recipe, test_size, seed)
    method = data.split_method
    X_train, y_train, X_test, y_test = data.X_train, data.y_train, data.X_test, data.y_test

    model.fit(X_train, y_train)
    y_pred = model.predict(X_test)

    # 4. Mesures.
    if family == "classification":
        scores = model.predict_proba(X_test) if hasattr(model, "predict_proba") else None
        evaluation = classification_metrics(y_test, y_pred, scores, labels=list(model.classes_))
    else:
        evaluation = regression_metrics(y_test, y_pred)

    # 5. Suivi MLflow : réglages, mesures, contexte et modèle.
    experiment = f"atelier-{family}"
    tags = {
        "family": family,
        "algorithm": algorithm,
        "dataset": dataset,
        "target": target,
        "requested_by": requested_by or "inconnu",
        "origin": "atelier",
    }
    if recipe:
        # La recette voyage avec le modèle : c'est ce qui permet de le recharger.
        tags["recipe"] = json.dumps(recipe, ensure_ascii=False)
    run_id = log_run(
        experiment,
        params={
            **values,
            "test_size": test_size,
            "split": method,
            "seed": seed,
            "recipe_steps": len(recipe["steps"]) if recipe else 0,
        },
        metrics=evaluation.metrics,
        tags=tags,
        model=model,
        sample=X_train.head(5),
    )
    if run_id is not None:
        register_model(run_id, f"atelier-{family}-{algorithm}")

    # 6. On garde le modèle pour l'expliquer ensuite.
    model_id = run_id or f"{store.LOCAL_PREFIX}{uuid.uuid4().hex[:12]}"
    store.remember(
        store.TrainedModel(
            model_id=model_id,
            family=family,
            algorithm=algorithm,
            dataset=dataset,
            target=target,
            model=model,
            X_train=X_train,
            X_test=X_test,
            y_test=y_test,
            recipe=recipe,
            labels=evaluation.labels,
        )
    )

    return TrainingOutcome(
        family=family,
        algorithm=algorithm,
        dataset=dataset,
        target=target,
        train_rows=len(X_train),
        test_rows=len(X_test),
        evaluation=evaluation,
        experiment=experiment,
        run_id=run_id,
        duration_seconds=round(time.perf_counter() - started, 3),
        feature_importances=_feature_importances(model, list(X_train.columns)),
        model_id=model_id,
        recipe_steps=len(recipe["steps"]) if recipe else 0,
    )


def _check_features(X: pd.DataFrame, with_recipe: bool = False) -> None:
    """Les algorithmes attendent des colonnes numériques et complètes."""
    import pandas as pd

    advice = "ajoutez une étape à la recette" if with_recipe else "ajoutez une recette (T6)"

    text_columns = [col for col in X.columns if not pd.api.types.is_numeric_dtype(X[col])]
    if text_columns:
        raise DataValidationError(
            "Colonnes non numériques : "
            + ", ".join(map(str, text_columns[:5]))
            + f". Il faut d'abord les encoder : {advice}."
        )
    missing = [col for col in X.columns if X[col].isna().any()]
    if missing:
        raise DataValidationError(
            "Valeurs manquantes dans : "
            + ", ".join(map(str, missing[:5]))
            + f". Il faut d'abord les compléter : {advice}."
        )


def _check_target(y: pd.Series, family: Task) -> None:
    import pandas as pd

    if y.isna().any():
        raise DataValidationError("La colonne cible contient des valeurs manquantes.")
    if family == "regression":
        if not pd.api.types.is_numeric_dtype(y) or pd.api.types.is_bool_dtype(y):
            raise DataValidationError("En régression, la cible doit être numérique.")
        return
    counts = y.value_counts()
    if len(counts) < 2:
        raise DataValidationError("La cible ne contient qu'une seule classe.")
    if len(counts) > MAX_CLASSES:
        raise DataValidationError(
            f"La cible a {len(counts)} valeurs différentes : c'est sans doute une régression."
        )
    if counts.min() < 2:
        raise DataValidationError(
            f"La classe « {counts.idxmin()} » n'a qu'une observation : impossible de la "
            "répartir entre entraînement et test."
        )


def _feature_importances(model: Any, columns: list[str]) -> list[tuple[str, float]]:
    """Importances fournies par le modèle lui-même (arbres et forêts).

    Pour les autres modèles, la liste est vide : l'importance par permutation, valable
    pour tous, est dans explain/importance.py (POST /explain).
    """
    importances = getattr(model, "feature_importances_", None)
    if importances is None:
        return []
    pairs = list(zip(columns, map(float, importances), strict=True))
    pairs.sort(key=lambda pair: pair[1], reverse=True)
    return pairs[:TOP_FEATURES]
