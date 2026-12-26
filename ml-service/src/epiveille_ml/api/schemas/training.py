"""Entraînement supervisé : la demande et le résultat (JSON en camelCase)."""

from typing import Any, Literal

from pydantic import Field

from epiveille_ml.api.schemas.common import ApiModel
from epiveille_ml.api.schemas.preprocessing import RecipeIn
from epiveille_ml.data.demo import DemoDataset
from epiveille_ml.ml.supervised.train import TrainingOutcome

SupervisedTask = Literal["classification", "regression"]


class TrainingRequest(ApiModel):
    family: SupervisedTask
    algorithm: str = Field(min_length=1, examples=["random_forest"])
    dataset: str = Field(min_length=1, examples=["demo:breast_cancer"])
    target: str = Field(min_length=1, examples=["diagnostic"])
    params: dict[str, Any] = Field(default_factory=dict, examples=[{"n_estimators": 200}])
    test_size: float = Field(
        0.25, ge=0.1, le=0.5, description="Part des lignes gardées pour le test"
    )
    # Recette de prétraitement (T6), apprise sur l'entraînement seul. Vide : aucune.
    recipe: RecipeIn | None = None
    # Rempli par le backend avec l'utilisateur connecté, pas par l'interface.
    requested_by: str | None = None


class FeatureImportanceOut(ApiModel):
    feature: str
    importance: float


class TrainingResult(ApiModel):
    # À donner à POST /explain pour expliquer ce modèle.
    model_id: str
    run_id: str | None
    experiment: str
    # Message affiché quand le run n'a pas pu être enregistré dans MLflow.
    tracking_warning: str | None
    family: SupervisedTask
    algorithm: str
    dataset: str
    target: str
    train_rows: int
    test_rows: int
    metrics: dict[str, float]
    labels: list[str]
    confusion_matrix: list[list[int]]
    feature_importances: list[FeatureImportanceOut]
    duration_seconds: float
    recipe_steps: int

    @classmethod
    def from_outcome(cls, outcome: TrainingOutcome) -> "TrainingResult":
        warning = None
        if outcome.run_id is None:
            warning = "Résultat non enregistré dans MLflow : voir les logs de ml-service."
        return cls(
            model_id=outcome.model_id,
            run_id=outcome.run_id,
            experiment=outcome.experiment,
            tracking_warning=warning,
            family=outcome.family,
            algorithm=outcome.algorithm,
            dataset=outcome.dataset,
            target=outcome.target,
            train_rows=outcome.train_rows,
            test_rows=outcome.test_rows,
            metrics=outcome.evaluation.metrics,
            labels=outcome.evaluation.labels,
            confusion_matrix=outcome.evaluation.confusion_matrix,
            feature_importances=[
                FeatureImportanceOut(feature=name, importance=value)
                for name, value in outcome.feature_importances
            ],
            duration_seconds=outcome.duration_seconds,
            recipe_steps=outcome.recipe_steps,
        )


class DemoDatasetOut(ApiModel):
    ref: str
    label: str
    task: SupervisedTask
    target: str
    description: str
    source: str
    rows: int
    columns: int

    @classmethod
    def from_demo(cls, dataset: DemoDataset, rows: int, columns: int) -> "DemoDatasetOut":
        return cls(
            ref=dataset.ref,
            label=dataset.label,
            task=dataset.task,
            target=dataset.target,
            description=dataset.description,
            source=dataset.source,
            rows=rows,
            columns=columns,
        )
