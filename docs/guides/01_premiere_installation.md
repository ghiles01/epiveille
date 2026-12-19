# 01 · Première installation

À faire une seule fois, sur chaque machine. Comptez 20 à 30 minutes, surtout du téléchargement.

## 1. Installer les outils

- **Git** : https://git-scm.com
- **Docker Desktop** : https://www.docker.com/products/docker-desktop. Au premier lancement,
  acceptez l'installation de WSL 2 si Windows la propose, puis redémarrez.
- **VS Code** : https://code.visualstudio.com. À l'ouverture du projet, acceptez les extensions
  recommandées (fichier `.vscode/extensions.json`).

Java, Python et Node ne sont **pas** nécessaires sur votre machine : tout tourne dans Docker.

Dans VS Code, activez **File > Auto Save** : un fichier non enregistré est la cause d'erreur la plus
fréquente (« j'ai modifié et rien ne change »).

## 2. Récupérer le projet

```
cd %USERPROFILE%
mkdir projets
cd projets
git clone https://github.com/ghiles01/epiveille.git
cd epiveille
```

`git clone` télécharge le dépôt dans un dossier `epiveille`. Il faut avoir été invité sur le dépôt
GitHub ; au premier `clone`, une fenêtre de connexion à GitHub s'ouvre.

Puis, une seule fois :

```
git config core.hooksPath .githooks
```

Cette commande active un garde-fou : Git refusera tout push direct sur `main`. On travaille
toujours sur une branche, puis on ouvre une pull request (`CONTRIBUTING.md`).

## 3. Créer le fichier `.env`

`.env` contient les réglages et les mots de passe de **votre** installation. Il n'est jamais envoyé
sur GitHub.

```
copy .env.example .env
code .env
```

(`code .env` ouvre le fichier dans VS Code ; `notepad .env` marche aussi.)

Remplacez au minimum :

| Variable | Quoi mettre |
|---|---|
| `POSTGRES_PASSWORD`, `DB_READONLY_PASSWORD` | Deux mots de passe de votre choix |
| `JWT_SECRET` | Une longue chaîne aléatoire, **au moins 32 caractères** |
| `INTERNAL_API_TOKEN` | Une autre longue chaîne aléatoire |
| `DEV_USERS_PASSWORD` | Le mot de passe des comptes de test |

Pour fabriquer une chaîne aléatoire sans rien installer (Docker doit être démarré) :

```
docker run --rm python:3.12-slim python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Ne mettez ni espace ni `#` dans les valeurs.

## 4. Vérifier les ports

La plateforme utilise ces ports sur votre machine : 3000 (interface), 8080 (backend),
15432 (base), 8000 (ml-service), 5000 (MLflow), 4200 (Prefect), 8025 (e-mails).

Si un autre programme en occupe un (un autre projet Docker, par exemple), le démarrage échoue avec
`port is already allocated` ou `bind: address already in use`. Deux solutions :

- arrêter l'autre programme ;
- ou changer le port dans `.env`, par exemple `FRONTEND_PORT=13000` et `BACKEND_PORT=18080`.
  Les adresses deviennent alors http://localhost:13000, etc.

Pour voir les conteneurs qui tournent déjà et leurs ports : `docker ps`.

## 5. Démarrer

Docker Desktop doit être ouvert (icône de la baleine immobile).

```
docker compose up -d --build
```

- `up` : crée et démarre les services.
- `-d` : en arrière-plan, la fenêtre reste utilisable.
- `--build` : construit les images. La première fois, comptez 10 à 20 minutes.

Puis vérifiez :

```
docker compose ps
```

Tous les services doivent être `running`, et `(healthy)` pour ceux qui ont un contrôle de santé.
Le backend met environ une minute à devenir `healthy`.

## 6. Se connecter

Ouvrez http://localhost:3000 (ou votre `FRONTEND_PORT`).

Avec `SEED_DEV_USERS=true` dans `.env`, trois comptes de test existent, avec le mot de passe
`DEV_USERS_PASSWORD` :

| Compte | Rôle | Peut |
|---|---|---|
| `user@epiveille.local` | Utilisateur | Consulter, utiliser l'atelier |
| `expert@epiveille.local` | Expert | En plus : valider les alertes |
| `admin@epiveille.local` | Administrateur | En plus : gérer les comptes, mettre un modèle en service |

Pour vérifier que tout marche : page **Classification et régression**, bouton
**Entraîner le modèle**. Le résultat apparaît en quelques secondes, et le run est visible dans
MLflow (http://localhost:5000, expérience `atelier-classification`).

## 7. Les autres adresses

| Outil | Adresse |
|---|---|
| Documentation de ml-service (essayer les routes) | http://localhost:8000/docs |
| MLflow | http://localhost:5000 |
| Prefect | http://localhost:4200 |
| E-mails envoyés par la plateforme | http://localhost:8025 |

## 8. Arrêter

```
docker compose stop
```

Les données sont gardées. Le lendemain, `docker compose up -d` suffit (sans `--build`).

En cas de problème : `02_docker_au_quotidien.md`, section « Problèmes fréquents ».


## Agents IA (agent-service)

Le projet compte 10 services, dont `agent-service` (les agents IA). Dans ton `.env`, vérifie ces
lignes (elles sont dans `.env.example`) :

    AGENT_SERVICE_URL=http://agent-service:8100
    GROQ_API_KEY=

La clé Groq est gratuite : https://console.groq.com, puis **API Keys** et **Create API Key**.
Sans clé, tout le site marche ; seul l'assistant répond « clé manquante ».

Vérifie que le service tourne : `docker compose ps agent-service` doit afficher **healthy**.


## Sans installer Docker : GitHub Codespaces

Si votre PC est trop lent ou manque de place, lancez tout le projet dans le cloud de GitHub,
gratuitement (compte étudiant) : bouton vert **Code**, onglet **Codespaces**, **New with options**,
machine **4-core**. Les 10 services démarrent tout seuls ; le site peut être ouvert par un lien
public pendant les démos.

Mode d'emploi complet : [`.devcontainer/README.md`](../../.devcontainer/README.md)
(premier démarrage, chargement des données, mot de passe, lien public, arrêt).
