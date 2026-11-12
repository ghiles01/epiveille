# 12 · Ajouter un calcul planifié

Les calculs longs ou réguliers (collecte de la semaine, réentraînement, règles du mois, rejeu d'une
saison) sont des **flows** Prefect. Ils sont exécutés par le service `worker`, pas par l'API :
une route ne fait jamais attendre l'utilisateur plusieurs minutes.

Les flows sont dans `ml-service/src/epiveille_ml/flows/`, déclarés dans `flows/serve.py`.
Le flow `hello` est un exemple qui marche déjà.

## 1. Voir les flows

Interface de Prefect : http://localhost:4200, menu **Deployments**. Chaque flow déclaré y
apparaît (`hello`, `weekly-cycle`, `retrain`…). Le bouton **Run** le lance, et l'onglet **Runs**
montre ses messages.

Depuis la ligne de commande :

```
docker compose exec worker prefect deployment run "hello/hello"
```

(`"<nom du flow>/<nom du déploiement>"`). Le résultat s'affiche dans Prefect, onglet **Runs**.

## 2. Écrire un flow

Un flow est une fonction décorée par `@flow`. Ses étapes peuvent être des `@task` : Prefect les
affiche séparément et dit laquelle a échoué.

```python
"""Réentraînement du modèle de prévision. (Lot 3)"""

from prefect import flow, get_run_logger, task

from epiveille_ml.core import clock
from epiveille_ml.events import notify_backend
from epiveille_ml.lifecycle.policy import load_thresholds
from epiveille_ml.lifecycle.promotion import challenger_wins


@task
def evaluate(model_name: str) -> float:
    ...  # erreur du modèle sur les dernières semaines


@flow(name="retrain")
def retrain(model_name: str = "forecast-national") -> None:
    logger = get_run_logger()
    as_of = clock.today()                      # jamais date.today()
    logger.info("Réentraînement de %s au %s", model_name, as_of)

    champion = evaluate(model_name)
    challenger = ...                           # entraîner et évaluer le nouveau modèle
    thresholds = load_thresholds()
    if challenger_wins(champion, challenger,
                       min_improvement=thresholds["forecast"]["promotion"]["min_improvement"]):
        ...                                    # promouvoir le challenger (lifecycle/registry.py)
    notify_backend("retrain-done", {"model": model_name, "asOf": as_of.isoformat()})
```

Les règles :

- **la date** vient de `clock.today()`, pour que le rejeu fonctionne (section 5) ;
- **les paramètres** du flow sont simples (texte, nombres, dates) : Prefect les affiche et les
  enregistre ;
- **les seuils** viennent de `config/settings.yaml` (`lifecycle/policy.py`), jamais écrits dans
  le code ;
- **chaque entraînement** est enregistré dans MLflow avec `lifecycle.tracking.log_run` ;
- **à la fin**, on prévient le backend avec `notify_backend(...)` : il prépare les alertes et le
  bulletin. Si le backend ne répond pas, le flow continue (la fonction renvoie `False`) ;
- un flow **relancé** ne doit pas créer de doublons : vérifiez d'abord si le résultat existe déjà.

## 3. Le déclarer

Dans `flows/serve.py`, l'import et une ligne dans `serve(...)` :

```python
from epiveille_ml.flows.retrain import retrain
# …
retrain.to_deployment(name="retrain"),
```

Le worker redémarre tout seul quand un fichier Python change : le flow apparaît dans Prefect
quelques secondes plus tard. En cas de doute : `docker compose logs --tail 40 worker`.

## 4. Le programmer

Ajoutez un calendrier `cron` (minute, heure, jour du mois, mois, jour de la semaine), avec le
fuseau horaire : sans lui, Prefect compte en heure UTC.

```python
from prefect.schedules import Cron

PARIS = "Europe/Paris"
# …
weekly_cycle.to_deployment(name="weekly-cycle", schedule=Cron("0 6 * * 4", timezone=PARIS)),
monthly_rules.to_deployment(name="monthly-rules", schedule=Cron("0 7 1 * *", timezone=PARIS)),
```

Le premier se lance chaque jeudi à 6 h, le second le 1er du mois à 7 h. On n'ajoute un calendrier
qu'une fois le flow codé et testé : un flow programmé qui lève `NotImplementedYet` échoue à chaque
lancement.

## 5. Rejouer le passé

Pour montrer que la plateforme s'améliore au fil des semaines, le flow `replay` rejoue une saison
passée, semaine par semaine, en faisant croire au reste du code qu'on est à cette date :

```python
from datetime import date, timedelta

from epiveille_ml.core.clock import simulated

day = date(2023, 10, 2)
while day <= date(2024, 4, 15):
    with simulated(day):
        weekly_cycle()    # ne voit que les données connues à cette date
    day += timedelta(weeks=1)
```

Cela ne marche que si **tout** le code utilise `clock.today()` et respecte `as_of` (guide 11).

## 6. Lancer un flow depuis l'API

Pour une analyse demandée depuis l'interface (flow `analysis-job`), la route de ml-service lance
le flow sans l'attendre et renvoie l'identifiant de l'exécution (code 202) :

```python
from prefect.deployments import run_deployment

flow_run = run_deployment("analysis-job/analysis-job", parameters={"analysis_id": 12}, timeout=0)
return JobOut(job_id=str(flow_run.id), status="queued")
```

`timeout=0` : ne pas attendre la fin. La route `GET /jobs/{job_id}` lit ensuite son état.

## 7. Tester

Un flow s'appelle comme une fonction dans un test, sans serveur Prefect :

```python
from prefect.testing.utilities import prefect_test_harness

from epiveille_ml.flows.hello import hello


def test_hello():
    with prefect_test_harness():
        assert hello("équipe") == "Bonjour équipe : le worker fonctionne."
```

Testez surtout les fonctions appelées par le flow (calculs, règles) : elles se testent sans Prefect,
comme le reste du code.
