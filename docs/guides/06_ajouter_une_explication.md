# 06 · Ajouter une explication

Une méthode d'explicabilité dit **pourquoi** un modèle prédit ce qu'il prédit : quelles variables
comptent (importance), comment chacune joue (ALE), ce qu'il faudrait changer pour une autre
prédiction (contrefactuels), etc.

Les méthodes sont dans `ml-service/src/epiveille_ml/explain/`, une par fichier, famille
`explain` du registre. Elles sont toutes déclarées : `importance`, `shap`, `ale`,
`counterfactuals`, `surrogate`.

## La forme commune

La fonction déclarée renvoie un objet qui a une méthode `explain` (`core/interfaces.py`) :

```python
def explain(self, model, X: pd.DataFrame) -> dict[str, Any]: ...
```

- `model` : un modèle **déjà entraîné** ;
- `X` : les lignes à expliquer, **après** la recette de prétraitement (ce que le modèle a vu) ;
- le résultat est un dictionnaire **transformable en JSON** : des `float`, `int`, `str`, listes et
  dictionnaires Python, jamais de tableau numpy ni de DataFrame. L'interface en fait un graphique.

Une méthode qui a besoin de plus (la cible `y` pour la permutation, par exemple) ajoute un paramètre
avec une valeur par défaut : `def explain(self, model, X, y=None)`.

## Exemple : importance des variables

Déclaration actuelle dans `explain/importance.py` : un réglage `method`, `builtin` ou `permutation`.

```python
from epiveille_ml.core.errors import DataValidationError


class _Importance:
    def __init__(self, method: str) -> None:
        self.method = method

    def explain(self, model: Any, X: pd.DataFrame, y: pd.Series | None = None) -> dict[str, Any]:
        if self.method == "builtin":
            values = getattr(model, "feature_importances_", None)
            if values is None:
                raise DataValidationError(
                    "Ce modèle ne fournit pas d'importances : choisissez « permutation »."
                )
        else:
            if y is None:
                raise DataValidationError("La méthode « permutation » a besoin de la cible.")
            from sklearn.inspection import permutation_importance

            values = permutation_importance(model, X, y, n_repeats=5, random_state=0).importances_mean

        pairs = sorted(zip(X.columns, map(float, values), strict=True), key=lambda p: p[1], reverse=True)
        return {
            "method": self.method,
            "importances": [{"feature": str(name), "importance": value} for name, value in pairs],
        }


@register(
    "explain",
    "importance",
    ...                       # déclaration inchangée
    implemented=True,
)
def importance(**params: Any) -> Any:
    return _Importance(**params)
```

- Une erreur « normale » (mauvais choix de l'utilisateur) lève `DataValidationError` : l'interface
  affiche le message (code 422).
- `float(...)` convertit les nombres numpy en nombres Python, transformables en JSON.

## Où l'explication est utilisée

La route `POST /explain` de ml-service (`api/routers/explain.py`, lot 2) :

1. recharge le modèle depuis MLflow : `mlflow.sklearn.load_model(f"runs:/{run_id}/model")` ;
2. recharge la recette de prétraitement enregistrée avec lui et l'applique aux lignes ;
3. crée la méthode avec `registry.create("explain", method, **params)` et appelle `explain`.

Pour coder cette route, voir le guide 07.

## Tester

```python
from sklearn.ensemble import RandomForestClassifier

from epiveille_ml.core import registry
from epiveille_ml.data.demo import load_demo


def test_builtin_importance_of_a_forest():
    table = load_demo("demo:breast_cancer")
    X, y = table.drop(columns=["diagnostic"]), table["diagnostic"]
    model = RandomForestClassifier(n_estimators=20, random_state=0).fit(X, y)

    result = registry.create("explain", "importance", method="builtin").explain(model, X)

    assert len(result["importances"]) == X.shape[1]
    values = [item["importance"] for item in result["importances"]]
    assert values == sorted(values, reverse=True)
```

```
docker compose exec ml-service pytest
```
