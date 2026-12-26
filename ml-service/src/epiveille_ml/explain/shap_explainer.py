"""SHAP : contribution de chaque variable à une prédiction. (Lot 2, codé en T7)

- Arbres, forêts, gradient boosting : TreeSHAP, exact et rapide (shap.TreeExplainer).
- Autres modèles (pipelines, SVM, voisins…) : SHAP par permutation, qui ne regarde que
  les prédictions du modèle. Les variables « absentes » sont remplacées par des lignes
  de l'entraînement (le fond, au plus BACKGROUND_ROWS lignes).

Ce qui est expliqué :
- régression : la valeur prédite ;
- classification : la probabilité de la classe prédite pour chaque ligne (deux classes :
  toujours la seconde classe, la « positive »). Exception : TreeSHAP sur un gradient
  boosting à deux classes explique le score brut (log-odds), dit dans « output ».

Le résultat contient :
- global : la moyenne des |SHAP| par variable, sur les lignes expliquées ;
- rows : pour chaque ligne, la valeur de base, la prédiction et les variables qui ont le
  plus poussé (TOP_CONTRIBUTIONS) ;
- interactions (arbres seulement, si demandé) : les paires de variables qui agissent ensemble.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from epiveille_ml.core.registry import Param, register
from epiveille_ml.explain._common import TOP_CONTRIBUTIONS, is_tree_model, plain, ranked

if TYPE_CHECKING:
    import pandas as pd

BACKGROUND_ROWS = 100
INTERACTION_ROWS = 50
TOP_INTERACTIONS = 10


class _Shap:
    def __init__(self, interactions: bool = True) -> None:
        self.interactions = interactions

    def explain(
        self,
        model: Any,
        X: pd.DataFrame,
        y: pd.Series | None = None,
        background: pd.DataFrame | None = None,
        task: str = "classification",
    ) -> dict[str, Any]:
        import numpy as np
        import shap as shap_lib

        classes = list(getattr(model, "classes_", []))
        classification = task == "classification" and bool(classes)
        tree = is_tree_model(model)
        pool = background if background is not None else X
        background = pool.sample(n=min(BACKGROUND_ROWS, len(pool)), random_state=0)

        if tree:
            explainer = shap_lib.TreeExplainer(model)
            explanation = explainer(X)
            algorithm = "tree"
        else:
            predict = model.predict_proba if classification else model.predict
            masker = shap_lib.maskers.Independent(background, max_samples=BACKGROUND_ROWS)
            explainer = shap_lib.Explainer(
                predict, masker, algorithm="permutation", seed=0, feature_names=list(X.columns)
            )
            explanation = explainer(X, max_evals=max(2 * X.shape[1] + 1, 100))
            algorithm = "permutation"

        values = np.asarray(explanation.values, dtype=float)
        base = np.asarray(explanation.base_values, dtype=float)
        output = "valeur prédite"
        explained: list[Any] = []
        if values.ndim == 3:
            # Une matrice par classe : on garde la classe prédite (deux classes : la seconde).
            if len(classes) == 2:
                chosen = np.ones(len(X), dtype=int)
                output = f"probabilité de « {classes[1]} »"
            else:
                chosen = np.argmax(model.predict_proba(X), axis=1)
                output = "probabilité de la classe prédite"
            rows = np.arange(len(X))
            values = values[rows, :, chosen]
            base = base[rows, chosen] if base.ndim == 2 else base[chosen]
            explained = [classes[i] for i in chosen]
        elif classification:
            output = f"score brut (log-odds) de « {classes[-1]} »"
            explained = [classes[-1]] * len(X)
        base = np.broadcast_to(base, (len(X),))

        features = [str(col) for col in X.columns]
        predictions = model.predict(X)
        result: dict[str, Any] = {
            "method": "shap",
            "algorithm": algorithm,
            "output": output,
            "baseValue": float(np.mean(base)),
            "global": ranked(features, np.abs(values).mean(axis=0), "meanAbsShap"),
            "rows": [
                {
                    "position": position,
                    "prediction": plain(predictions[position]),
                    "explainedClass": plain(explained[position]) if explained else None,
                    "baseValue": float(base[position]),
                    "contributions": [
                        {**item, "value": plain(X.iloc[position][item["feature"]])}
                        for item in ranked(features, values[position], "shap")[:TOP_CONTRIBUTIONS]
                    ],
                }
                for position in range(len(X))
            ],
            "interactions": None,
            "note": None,
        }
        if self.interactions:
            if tree:
                result["interactions"], result["note"] = _interactions(explainer, X, features)
            else:
                result["note"] = "Interactions calculées seulement pour les arbres (TreeSHAP)."
        return result


def _interactions(
    explainer: Any, X: pd.DataFrame, features: list[str]
) -> tuple[list[dict[str, Any]] | None, str | None]:
    """Les paires de variables les plus liées : moyenne des |valeurs d'interaction SHAP|."""
    import numpy as np

    try:
        raw = np.asarray(explainer.shap_interaction_values(X.head(INTERACTION_ROWS)), dtype=float)
    except Exception as error:  # modèle non pris en charge par shap : on le dit, sans planter
        return None, f"Interactions indisponibles pour ce modèle ({type(error).__name__})."
    if raw.ndim == 4:  # une matrice par classe : (lignes, variables, variables, classes)
        raw = raw[..., -1]
    matrix = np.abs(raw).mean(axis=0)
    pairs = [
        # Matrice symétrique : l'interaction d'une paire est répartie sur [i, j] et [j, i].
        {"features": [features[i], features[j]], "meanAbsInteraction": float(matrix[i, j] * 2)}
        for i in range(len(features))
        for j in range(i + 1, len(features))
    ]
    pairs.sort(key=lambda pair: pair["meanAbsInteraction"], reverse=True)
    return pairs[:TOP_INTERACTIONS], None


@register(
    "explain",
    "shap",
    "SHAP",
    description="Contribution de chaque variable, avec interactions pour les arbres (TreeSHAP).",
    params=(Param("interactions", "bool", True, "Calculer les interactions"),),
    implemented=True,
)
def shap(**params: Any) -> Any:
    return _Shap(**params)
