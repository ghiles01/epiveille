# 05 · Ajouter une étape de prétraitement

Une étape de prétraitement transforme un tableau : remplir les valeurs manquantes, encoder une
colonne texte, mettre à l'échelle… Les étapes s'enchaînent dans une **recette**
(`preprocessing/recipe.py`), enregistrée avec le modèle pour être rejouée à l'identique.

Les étapes sont rangées par catégorie dans `ml-service/src/epiveille_ml/preprocessing/steps/`
(`missing.py`, `encoding.py`, `scaling.py`, `outliers.py`…).

## La règle d'or : apprendre sur l'entraînement seulement

Une étape a deux méthodes :

- `fit(df)` **apprend** ce dont elle a besoin (une médiane, une liste de catégories, une moyenne et
  un écart-type), **uniquement sur les données d'entraînement** ;
- `transform(df)` **applique** ce qui a été appris, sans rien réapprendre, aux données
  d'entraînement, de test et aux nouvelles données.

Si `transform` calculait la médiane du tableau qu'on lui donne, le test « verrait » ses propres
valeurs : les mesures du modèle seraient trop optimistes. C'est la fuite de données la plus courante.

## Exemple : remplir les valeurs manquantes

Voici la déclaration initiale de l'étape, avant son implémentation dans `steps/missing.py`.

```python
@register(
    "preprocessing",
    "impute",
    "Remplir les valeurs manquantes",
    description="Remplace les trous par une valeur calculée.",
    params=(
        Param("strategy", "choice", "median", "Méthode",
              choices=("mean", "median", "most_frequent", "knn", "ffill")),
        Param("columns", "str", "", "Colonnes", help="Noms séparés par des virgules. Vide = toutes."),
    ),
)
def impute(**params: Any) -> Any:
    raise NotImplementedYet("Remplir les valeurs manquantes", "lot 2")
```

L'exemple simplifié ci-dessous se limite à `mean`, `median` et `most_frequent`.
Le fichier du projet prend aussi en charge `knn` et `ffill`.

```python
from epiveille_ml.core.errors import NotImplementedYet
from epiveille_ml.preprocessing.steps.base import BaseStep


class _Impute(BaseStep):
    def __init__(self, strategy: str, columns: str) -> None:
        if strategy in ("knn", "ffill"):
            raise NotImplementedYet(f"Imputation {strategy}", "lot 2")
        self.strategy = strategy
        self.columns = [name.strip() for name in columns.split(",") if name.strip()]
        self.values: dict[str, Any] = {}

    def fit(self, df: pd.DataFrame) -> _Impute:
        columns = self.columns or self._default_columns(df)
        for name in columns:
            if self.strategy == "mean":
                self.values[name] = df[name].mean()
            elif self.strategy == "median":
                self.values[name] = df[name].median()
            else:
                self.values[name] = df[name].mode().iloc[0]
        return self

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        return df.fillna(self.values)  # renvoie une copie : df n'est pas modifié

    def _default_columns(self, df: pd.DataFrame) -> list[str]:
        if self.strategy == "most_frequent":
            return list(df.columns)
        return list(df.select_dtypes("number").columns)


@register(
    "preprocessing",
    "impute",
    ...,                      # déclaration inchangée
    implemented=True,
)
def impute(**params: Any) -> Any:
    return _Impute(**params)
```

Ce qu'il faut retenir :

- la fonction déclarée renvoie un **objet** qui a `fit` et `transform` ;
- `BaseStep` (`steps/base.py`) fournit un `fit` qui ne fait rien, pour les étapes qui n'apprennent
  rien (supprimer une colonne, par exemple) : il suffit alors de coder `transform` ;
- `transform` ne modifie jamais le tableau reçu : il en renvoie un nouveau ;
- le réglage `columns` arrive sous forme de texte : on le découpe soi-même ;
- en haut du fichier, ajoutez `import pandas as pd` dans le bloc `if TYPE_CHECKING:` pour les
  annotations, comme dans les autres fichiers.

## Utiliser l'étape dans une recette

```python
from epiveille_ml.preprocessing.recipe import Recipe, RecipeStep

recipe = Recipe([
    RecipeStep("impute", {"strategy": "median"}),
    RecipeStep("scale", {}),
])
recipe.fit(train)                    # apprend sur l'entraînement
test_ready = recipe.transform(test)  # applique au test, sans réapprendre
recipe.to_dict()                     # configuration sérialisable en JSON
```

Les clés disponibles : http://localhost:8000/algorithms?family=preprocessing, ou la page
**Prétraitement** de l'interface.

Même une recette vide renvoie une copie du tableau. Si vous modifiez les étapes ou leurs
paramètres après l'apprentissage, relancez `fit` ou `fit_resample` avant tout nouveau `transform`.

## Équilibrer les classes à l'entraînement

Séparez les données avant d'apprendre la recette. Dans cet exemple, seule la variable
`x` est imputée. La cible de classification `y` sert à équilibrer les classes.

```python
import pandas as pd

from epiveille_ml.preprocessing.recipe import Recipe, RecipeStep

train = pd.DataFrame({"x": [1, None, 3, 5], "y": ["A", "A", "A", "B"]})
test = pd.DataFrame({"x": [None, 10, 20], "y": ["A", "A", "B"]})
recipe = Recipe([
    RecipeStep("impute", {"columns": "x", "strategy": "median"}),
    RecipeStep("balance", {"method": "oversample", "target": "y"}),
])

train_ready = recipe.fit_resample(train)
test_ready = recipe.transform(test)

assert train_ready["y"].value_counts().to_dict() == {"A": 3, "B": 3}
assert test_ready["y"].equals(test["y"])
assert test_ready["x"].tolist() == [3, 10, 20]
```

`fit_resample(train)` apprend les étapes dans l'ordre et renvoie le tableau équilibré.
`fit(train)` renvoie la recette. Un appel ultérieur à `transform(train)` ne reproduit
pas l'équilibrage, car `transform` ignore toujours le rééchantillonnage. Utilisez
`transform` pour le test et les nouvelles observations.

`to_dict()` conserve les clés et les paramètres des étapes. Pour retrouver la médiane
de l'exemple après un chargement avec `Recipe.from_dict(...)`, il faut réapprendre la
recette sur l'entraînement. Pour prédire directement, conservez la recette apprise
avec le modèle.

## Tester

Le test doit vérifier la règle d'or : la valeur vient de l'entraînement, pas du test.

```python
import pandas as pd

from epiveille_ml.core import registry


def test_impute_uses_the_training_median():
    train = pd.DataFrame({"age": [10.0, 20.0, None, 40.0]})
    test = pd.DataFrame({"age": [None, 100.0]})

    step = registry.create("preprocessing", "impute", strategy="median")
    step.fit(train)
    result = step.transform(test)

    assert result["age"].tolist() == [20.0, 100.0]  # médiane de l'entraînement : 20
    assert test["age"].isna().sum() == 1             # le tableau d'origine est intact
```

```
docker compose exec ml-service pytest
```
