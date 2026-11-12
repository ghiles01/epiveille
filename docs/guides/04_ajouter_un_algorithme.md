# 04 · Ajouter un algorithme

Un algorithme se déclare **une seule fois**, en Python, avec `@register`. L'API, le backend et
l'interface le découvrent tout seuls : il apparaît dans les listes et son formulaire de réglages
est construit automatiquement. Il n'y a rien à modifier dans le backend, l'interface ou les contrats.

L'exemple complet à copier est la forêt aléatoire : `random_forest` dans
`ml-service/src/epiveille_ml/ml/supervised/classifiers.py`.

## 1. Trouver le bon fichier

Beaucoup d'algorithmes sont déjà déclarés, avec leurs réglages, et répondent « pas encore
implémenté ». Cherchez d'abord le vôtre : souvent, il ne reste qu'à écrire le corps de la fonction.

| Famille | Fichier (dans `ml-service/src/epiveille_ml/`) | Déjà déclarés |
|---|---|---|
| `classification` | `ml/supervised/classifiers.py` | arbre, forêt ✅, gradient boosting, SVM, k plus proches voisins, régression logistique, Bayes naïf |
| `regression` | `ml/supervised/regressors.py` | linéaire, ridge, lasso, forêt ✅, gradient boosting, SVR, k plus proches voisins |
| `forecasting` | `ml/forecasting/` (`baselines.py`, `sarima.py`, `gbm_quantile.py`) | persistance, moyenne saisonnière, SARIMA, LightGBM par quantiles |
| `clustering` | `ml/clustering/algorithms.py`, `dtw.py` | k-means, hiérarchique, DBSCAN, mélange gaussien, k-means DTW |
| `rules` | `ml/rules/mining.py`, `sequences.py` | Apriori, FP-Growth, séquences |
| `anomalies` | `ml/anomalies/detectors.py` | Isolation Forest, LOF, One-Class SVM |
| `preprocessing` | voir le guide 05 | |
| `explain` | voir le guide 06 | |

La liste à jour : http://localhost:8000/algorithms (ou la page de l'interface correspondante).

## 2. Écrire la fonction

Exemple : coder l'arbre de décision, déjà déclaré dans `classifiers.py`.

Avant :

```python
@register(
    "classification",
    "decision_tree",
    "Arbre de décision",
    description="Très lisible, sert de point de comparaison.",
    params=(
        Param("max_depth", "int", 5, "Profondeur maximale", min=1, max=50),
        Param("random_state", "int", 42, "Graine aléatoire"),
    ),
)
def decision_tree(**params: Any) -> Any:
    raise NotImplementedYet("Arbre de décision", "lot 2")
```

Après :

```python
@register(
    "classification",
    "decision_tree",
    "Arbre de décision",
    description="Très lisible, sert de point de comparaison.",
    params=(
        Param("max_depth", "int", 5, "Profondeur maximale", min=1, max=50),
        Param("random_state", "int", 42, "Graine aléatoire"),
    ),
    implemented=True,
)
def decision_tree(**params: Any) -> Any:
    from sklearn.tree import DecisionTreeClassifier

    return DecisionTreeClassifier(**params)
```

Trois changements :

1. `implemented=True` : l'interface affiche « Disponible » et propose l'algorithme.
2. L'`import` est **dans** la fonction : le service démarre plus vite, scikit-learn n'est chargé
   qu'au premier usage.
3. La fonction **renvoie l'objet non entraîné**. Elle reçoit les réglages déjà convertis et
   vérifiés (types, bornes, choix) ; un réglage absent vaut sa valeur par défaut.

C'est fini : la page **Classification et régression** propose maintenant l'arbre de décision,
et l'entraînement, les mesures et MLflow fonctionnent sans autre changement.

## 3. Les réglages (`Param`)

```python
Param("nom", "type", valeur_par_defaut, "Libellé affiché", min=..., max=..., choices=(...), help="...")
```

| Type | Champ affiché | Exemple |
|---|---|---|
| `int` | nombre entier | `Param("n_neighbors", "int", 5, "Nombre de voisins", min=1, max=200)` |
| `float` | nombre décimal | `Param("C", "float", 1.0, "Régularisation (C)", min=0.001)` |
| `bool` | case à cocher | `Param("fit_intercept", "bool", True, "Avec constante")` |
| `choice` | liste déroulante | `Param("kernel", "choice", "rbf", "Noyau", choices=("rbf", "linear", "poly"))` |
| `str` | texte libre | `Param("columns", "str", "", "Colonnes", help="Séparées par des virgules")` |

- Le **nom** doit être celui attendu par la bibliothèque, pour pouvoir écrire `Classe(**params)`.
  Sinon, traduisez dans la fonction : `return SVC(C=params["C"], kernel=params["kernel"])`.
- Valeur par défaut `None` : le champ est vide dans l'interface (« sans limite », par exemple).
- Le test `test_declared_defaults_are_valid` vérifie automatiquement chaque déclaration :
  une valeur par défaut hors bornes ou absente des choix le fait échouer.

## 4. Ce que doit renvoyer la fonction, selon la famille

Chaque famille respecte une forme commune (`core/interfaces.py`). Les objets de scikit-learn la
respectent déjà pour la plupart.

| Famille | L'objet renvoyé doit avoir |
|---|---|
| `classification`, `regression` | `fit(X, y)` et `predict(X)` ; `predict_proba(X)` en classification si possible (pour l'AUC) |
| `forecasting` | `fit(history)` et `predict(horizon_weeks, quantiles)` : une ligne par horizon, une colonne par quantile |
| `clustering` | `fit_predict(X)` : un numéro de groupe par ligne, `-1` pour le bruit |
| `rules` | `mine(transactions)` : une ligne par règle avec `antecedents`, `consequents`, `support`, `confidence`, `lift` |
| `anomalies` | `fit(X)` et `score(X)` : plus le score est élevé, plus la ligne est anormale |

Si la bibliothèque n'a pas exactement cette forme, écrivez une petite classe qui l'adapte, dans le
même fichier :

```python
class _IsolationForestDetector:
    def __init__(self, **params):
        from sklearn.ensemble import IsolationForest

        self._model = IsolationForest(**params)

    def fit(self, X):
        self._model.fit(X)
        return self

    def score(self, X):
        # scikit-learn : plus bas = plus anormal. Notre règle : plus haut = plus anormal.
        return -self._model.score_samples(X)
```

## 5. Une bibliothèque qui n'est pas encore installée

Ajoutez-la dans `ml-service/requirements.txt` (par exemple `lightgbm>=4.5`), puis
`docker compose up -d --build ml-service worker` (guide 02).

## 6. Tester

Ajoutez un test dans `ml-service/tests/`. Pour un algorithme supervisé, le plus simple est
d'entraîner sur un jeu de démonstration (voir `tests/test_training.py`) :

```python
from epiveille_ml.ml.supervised.train import train


def test_decision_tree_on_demo_dataset(tracking):
    outcome = train(
        "classification", "decision_tree", "demo:breast_cancer", "diagnostic",
        params={"max_depth": 3},
    )
    assert outcome.evaluation.metrics["accuracy"] > 0.85
```

Puis :

```
docker compose exec ml-service pytest
```

## 7. Si l'enregistrement dans MLflow échoue

Les modèles sont enregistrés dans MLflow au format sûr **skops**, qui refuse de recharger des types
qu'on ne lui a pas déclarés. Si le résultat affiche « Résultat non enregistré dans MLflow » et que
les logs de ml-service contiennent `untrusted types`, ajoutez le type cité dans
`TRUSTED_SKOPS_TYPES` (`lifecycle/tracking.py`), après avoir vérifié qu'il vient bien de la
bibliothèque utilisée :

```
docker compose logs --tail 50 ml-service
```
