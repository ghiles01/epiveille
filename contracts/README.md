# Contrats des API

Un contrat décrit chaque route d'un service et la forme exacte de ses données JSON
(format OpenAPI). Il permet à chaque partie de vérifier qu'elle parle bien à l'autre.

| Fichier | Produit par | Vérifié par |
|---|---|---|
| `ml-service.openapi.json` | ml-service (FastAPI), à partir du code de `api/` | les trois services, voir ci-dessous |

## Qui vérifie quoi

- **ml-service** : le test `tests/test_contract.py` échoue si le fichier ne correspond plus au code.
- **backend** : le test `MlServiceContractTest` échoue si un record Java (`mlclient/`) n'a pas
  les mêmes champs que le schéma Python correspondant.
- **frontend** : les types de `src/api/generated/ml-service.ts` sont générés depuis ce fichier ;
  GitHub échoue s'ils ne sont pas à jour.

## Après une modification d'une route ou d'un schéma dans ml-service

```
docker compose exec ml-service python -m epiveille_ml.api.openapi_export
docker compose exec frontend npm run gen:api
```

Puis mettre à jour le record Java concerné dans `backend/src/main/java/fr/epiveille/mlclient/`
si un champ a été ajouté, supprimé ou renommé, et mettre les trois fichiers dans le même commit.

Ne jamais modifier `ml-service.openapi.json` ni `ml-service.ts` à la main : ils sont réécrits
à chaque génération.

Documentation interactive de ml-service (essayer les routes) : http://localhost:8000/docs
