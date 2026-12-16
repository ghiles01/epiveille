# 02 · Docker au quotidien

Toutes les commandes se lancent depuis le dossier du projet (celui qui contient
`docker-compose.yml`).

## Les commandes de tous les jours

| Je veux… | Commande |
|---|---|
| Démarrer la plateforme | `docker compose up -d` |
| Voir l'état des services | `docker compose ps` |
| Lire les messages d'un service | `docker compose logs -f ml-service` (Ctrl+C pour sortir) |
| Lire les 100 dernières lignes | `docker compose logs --tail 100 backend` |
| Redémarrer un service | `docker compose restart backend` |
| Arrêter, en gardant les données | `docker compose stop` |
| Ouvrir un terminal dans un conteneur | `docker compose exec ml-service bash` (`sh` pour `frontend`) |
| Lancer une commande dans un conteneur | `docker compose exec ml-service pytest` |

Remplacez `ml-service` ou `backend` par le service qui vous intéresse : `frontend`, `worker`, `db`,
`mlflow`, `prefect`, `sandbox`, `mailpit`.

## Mon changement est-il pris en compte ?

| Je modifie… | Ce qui se passe | À faire |
|---|---|---|
| Un fichier Python de `ml-service/src/` | ml-service et le worker redémarrent seuls | Rien (attendre 2 ou 3 secondes) |
| Un fichier de `frontend/src/` | La page se met à jour seule | Rien |
| Un fichier Java ou `application.yml` du backend | Rien : le backend est compilé dans son image | `docker compose up -d --build backend` |
| `ml-service/requirements.txt` | Rien | `docker compose up -d --build ml-service worker` |
| `backend/pom.xml` | Rien | `docker compose up -d --build backend` |
| `config/settings.yaml` | Relu au prochain calcul | Rien |
| `.env` | Rien : les variables sont lues au démarrage | `docker compose up -d` (recrée les services concernés) |
| `docker-compose.yml` | Rien | `docker compose up -d` |

## Ajouter une bibliothèque

**Python** : ajoutez une ligne dans `ml-service/requirements.txt` (avec une version minimale,
par exemple `shap>=0.46`), puis :

```
docker compose up -d --build ml-service worker
```

**JavaScript** :

```
docker compose exec frontend npm install nom-du-paquet
```

La commande met à jour `package.json` et `package-lock.json` : ajoutez les deux au commit.
Les autres membres de l'équipe, après avoir récupéré votre commit, lancent :

```
docker compose up -d --build -V frontend
```

`-V` recrée le dossier `node_modules` du conteneur ; sans lui, l'ancien reste en place.

**Java** : ajoutez la dépendance dans `backend/pom.xml`, puis
`docker compose up -d --build backend`.

## Regarder dans la base

```
docker compose exec db psql -U epiveille -d epiveille
```

(remplacez `epiveille` par vos valeurs `POSTGRES_USER` et `POSTGRES_DB` si vous les avez changées).

Quelques commandes de `psql` : `\dn` (schémas), `\dt app.*` (tables du schéma app),
`\d app.users` (colonnes d'une table), `\q` (quitter).

On peut aussi se connecter avec un outil graphique (DBeaver, pgAdmin) : hôte `localhost`,
port `15432` (ou votre `DB_PORT`), utilisateur et mot de passe de `.env`.

## Repartir de zéro

```
docker compose down
```

Supprime les conteneurs et les réseaux, **garde** les données. Puis `docker compose up -d`.

```
docker compose down -v
```

Supprime **aussi toutes les données** : base, runs MLflow, historique Prefect. Le prochain démarrage
recrée tout à vide (comptes de test compris). À faire seulement si la base est dans un état
incohérent, ou après un changement de mot de passe de la base dans `.env`.

## Problèmes fréquents

| Message ou symptôme | Cause | Solution |
|---|---|---|
| `error during connect` ou `Cannot connect to the Docker daemon` | Docker Desktop n'est pas démarré | Ouvrir Docker Desktop, attendre que la baleine soit immobile |
| `port is already allocated` | Un autre programme utilise le port | `docker ps` pour le trouver, ou changer le port dans `.env` (guide 01) |
| Un service reste `unhealthy` ou `restarting` | Il plante au démarrage | `docker compose logs --tail 80 <service>` : l'erreur est dans les dernières lignes |
| `password authentication failed` dans les logs | Mot de passe de la base changé dans `.env` après la création | Remettre l'ancien, ou `docker compose down -v` (efface les données) |
| La connexion échoue avec les comptes de test | Mot de passe changé dans `.env` après leur création | Ils sont créés une seule fois : utiliser l'ancien, ou repartir de zéro |
| « J'ai modifié, rien ne change » | Fichier non enregistré, ou service qui demande une reconstruction | Activer Auto Save ; voir le tableau « Mon changement est-il pris en compte ? » |
| `\r: command not found` ou `bad interpreter` | Fichier enregistré avec des fins de ligne Windows (CRLF) | En bas à droite de VS Code, cliquer `CRLF` et choisir `LF`, enregistrer |
| Erreur 502 dans l'interface | ml-service ne répond pas | `docker compose logs --tail 80 ml-service` |
| Erreur 501 dans l'interface | Fonctionnalité pas encore codée | Normal : le message indique le lot concerné |
| Plus de place sur le disque | Vieilles images Docker | `docker system prune` (supprime ce qui n'est plus utilisé, garde les volumes) |


## agent-service au quotidien

| But | Commande |
|---|---|
| Voir s'il tourne | `docker compose ps agent-service` |
| Lire ses messages | `docker compose logs -f agent-service` |
| Le reconstruire après un changement de `requirements.txt` | `docker compose up -d --build agent-service` |
| Le redémarrer | `docker compose restart agent-service` |
| Tester ses routes | http://localhost:8100/docs |

Le code est monté dans le conteneur : une modification d'un fichier `.py` recharge le service
tout seul.
