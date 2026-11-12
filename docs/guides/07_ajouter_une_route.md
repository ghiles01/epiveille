# 07 · Ajouter une route

Une donnée calculée par ml-service traverse trois couches avant d'être affichée :

```
ml-service (calcule)  ->  backend (vérifie l'utilisateur, relaie)  ->  frontend (affiche)
```

L'exemple complet, à relire avant de commencer, est l'entraînement de l'étape 7 :

| Couche | Fichiers |
|---|---|
| ml-service | `api/schemas/training.py`, `api/routers/training.py`, `ml/supervised/train.py` |
| backend | `mlclient/TrainingRequest.java`, `TrainingResult.java`, `MlServiceClient.java`, `training/TrainingController.java` |
| frontend | `api/types.ts`, `features/training/TrainingPage.tsx` |
| tests | `tests/test_api.py`, `training/TrainingControllerTest.java`, `mlclient/MlServiceClientTest.java` |

Beaucoup de routes existent déjà et répondent 501 : cherchez la vôtre dans
`api/routers/` (ml-service) et dans les `*Controller.java` (backend) avant d'en créer une.

## A. Dans ml-service

### 1. Le schéma : la forme du JSON

Dans `ml-service/src/epiveille_ml/api/schemas/<domaine>.py`. On hérite de `ApiModel` et on écrit
les champs en Python (`snake_case`) : le JSON sera en camelCase.

```python
from typing import Literal

from epiveille_ml.api.schemas.common import ApiModel


class ForecastOut(ApiModel):
    region_code: str             # JSON : regionCode
    region_name: str
    week: str
    horizon_weeks: int           # JSON : horizonWeeks
    value: float
    lower: float
    upper: float
    phase: Literal["calm", "rising", "peak", "falling"]
    model_version: str
```

(Ce sont les champs que l'interface affiche déjà, avec des données fictives : voir le record
`Forecast` de `backend/.../epidemic/EpidemicController.java`.)

Un `Literal` plutôt qu'un `str` quand les valeurs possibles sont connues : elles apparaissent dans
le contrat et dans les types TypeScript.

### 2. La route

Dans `api/routers/<domaine>.py` :

```python
from fastapi import APIRouter

from epiveille_ml.api.schemas.forecasts import ForecastOut
from epiveille_ml.db.repositories import forecasts as forecasts_repo

router = APIRouter(prefix="/forecasts", tags=["prévisions"])


@router.get("", response_model=list[ForecastOut])
def latest(region: str | None = None) -> list[ForecastOut]:
    """Les dernières prévisions, éventuellement pour une seule région."""
    return [ForecastOut(**row) for row in forecasts_repo.latest(region)]
```

- `def` et non `async def` : FastAPI exécute la fonction dans un fil à part, le calcul ne bloque
  pas les autres requêtes.
- Pas de SQL ici : les requêtes sont dans `db/repositories/` (guide 10).
- Un calcul de plus de quelques secondes ne se fait pas dans une route : il part dans un flow
  (guide 12), la route ne fait que lire le résultat.
- Les erreurs se lèvent avec les exceptions de `core/errors.py` ; l'API les transforme :

| Exception | Code | Quand |
|---|---|---|
| `DataValidationError` (ou `InvalidParamsError`) | 422 | Données ou réglages incorrects |
| `NotFoundError` | 404 | L'élément demandé n'existe pas |
| `NotImplementedYet("…", "lot X")` | 501 | Pas encore codé |

Un **nouveau** fichier de routes s'ajoute dans `api/main.py`, dans l'import et dans la boucle
`for module in (...)`.

Vérifiez sur http://localhost:8000/docs : la route y apparaît, avec un bouton **Try it out**.

### 3. Le contrat et le test

```
docker compose exec ml-service python -m epiveille_ml.api.openapi_export
```

Puis un test dans `ml-service/tests/` avec le `client` (guide 03) :

```python
def test_latest_forecasts(client):
    response = client.get("/forecasts", params={"region": "84"})
    assert response.status_code == 200
    assert {"regionCode", "value", "phase"} <= set(response.json()[0])
```

## B. Dans le backend

### 1. Le record

Dans `backend/src/main/java/fr/epiveille/mlclient/`, un record avec **exactement** les champs
camelCase du schéma Python. Ici, le record `Forecast` existe déjà dans `EpidemicController` :
on le déplace dans `mlclient/Forecast.java`, puisqu'il décrit maintenant une réponse de ml-service.

```java
@JsonIgnoreProperties(ignoreUnknown = true)
public record Forecast(
    String regionCode,
    String regionName,
    String week,
    int horizonWeeks,
    double value,
    double lower,
    double upper,
    String phase,
    String modelVersion) {
}
```

Ajoutez-le à la liste de `MlServiceContractTest` (`backend/src/test/.../mlclient/`) :
`Arguments.of(Forecast.class, "ForecastOut")`. Le test vérifie que les deux restent identiques.

### 2. La méthode du client

Dans `MlServiceClient.java`, toujours à l'intérieur de `call(...)` : c'est lui qui transforme les
erreurs de ml-service en erreurs lisibles pour l'interface.

```java
public List<Forecast> forecasts(String region) {
    return call(() -> restClient.get()
        .uri(uri -> uri.path("/forecasts")
            .queryParamIfPresent("region", Optional.ofNullable(region))
            .build())
        .retrieve()
        .body(new ParameterizedTypeReference<List<Forecast>>() {}));
}
```

### 3. Le controller

Dans le dossier du domaine (`epidemic/`, `alert/`…). Toute route `/api/**` demande d'être connecté
(`SecurityConfig`). Pour la réserver à un rôle : `@PreAuthorize("hasRole('EXPERT')")`
(un ADMIN a aussi les droits d'EXPERT, et un EXPERT ceux de USER).

```java
@GetMapping("/forecasts")
public List<Forecast> forecasts(@RequestParam(required = false) String region) {
    return ml.forecasts(region);
}
```

Pour connaître l'utilisateur connecté : ajoutez un paramètre `Authentication user`, puis
`user.getName()` donne son e-mail (voir `TrainingController`).

Une route pas encore codée lève `throw Todo.notImplemented("Ce qui manque", "lot 5");`.

### 4. Tester, puis reconstruire

Test sur le modèle de `TrainingControllerTest` (guide 03), puis :

```
docker compose run --rm backend-tests
docker compose up -d --build backend
```

Le backend n'a pas de rechargement automatique : il faut le reconstruire après chaque changement Java.

## C. Dans le frontend

```
docker compose exec frontend npm run gen:api
```

Puis dans `frontend/src/api/types.ts`, un alias vers le type généré :

```ts
export type Forecast = MlSchemas['ForecastOut']
```

La page l'utilise avec `useApi<Forecast[]>('/forecasts')` (guide 09). L'adresse est celle
du **backend** (`/api/forecasts`), sans le `/api` du début.

## Une route du backend seul

Les comptes, alertes, conversations et bulletins ne passent pas par ml-service : le controller lit
et écrit lui-même la base (schéma `app`) à travers un repository Spring. Voir `user/` pour un
exemple complet et le guide 10 pour créer la table.
