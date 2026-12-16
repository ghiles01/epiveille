# Travailler ensemble sur EpiVeille

Ce document fixe les règles de l'équipe. Les commandes pas à pas sont dans
`docs/guides/`, en commençant par `01_premiere_installation.md`.

## Qui fait quoi

Chaque lot a ses dossiers. On peut lire tout le code, mais on modifie d'abord ceux de son lot.
Pour toucher au dossier d'un autre lot, on prévient son responsable dans la pull request.

| Lot | Sujet | Dossiers principaux |
|---|---|---|
| 1 | Données, exploration, stockage | `ml-service/.../data/`, `exploration/`, `storage/`, `db/` |
| 2 | Prétraitement, apprentissage supervisé, explicabilité | `preprocessing/`, `ml/supervised/`, `explain/` |
| 3 | Prévision, cycle de vie des modèles (MLOps) | `ml/forecasting/`, `lifecycle/`, `flows/` |
| 4 | Clustering, règles d'association, anomalies | `ml/clustering/`, `ml/rules/`, `ml/anomalies/` |
| 5 | Requêtes, agent, rapports, alertes, bac à sable | `backend/` (`agent/`, `query/`, `alert/`, `report/`…), `sandbox/` |
| 6 | Interface | `frontend/` |

Le chemin complet des dossiers Python est `ml-service/src/epiveille_ml/`.

## Les règles du code

Ces règles évitent la plupart des conflits entre lots. Elles sont expliquées dans
`docs/architecture.md`.

1. **Le registre est la seule liste des algorithmes.** Un algorithme est déclaré une fois, avec
   `@register` en Python. Le backend et l'interface le découvrent tout seuls : on ne recopie
   jamais une liste d'algorithmes ailleurs.
2. **JSON en camelCase partout.** En Python on écrit `train_rows`, le JSON contient `trainRows`
   (classe `ApiModel`). En Java et en TypeScript, on écrit directement `trainRows`.
3. **Ce qui n'est pas codé le dit.** En Python : `raise NotImplementedYet("Ce qui manque", "lot 2")`.
   En Java : `throw Todo.notImplemented("Ce qui manque", "lot 5")`. L'interface affiche alors un
   message clair (code 501) au lieu d'une erreur obscure.
4. **Jamais `date.today()` dans le code métier.** On utilise `clock.today()`
   (`core/clock.py`), sinon le rejeu d'une saison passée devient impossible.
5. **Le worker calcule, l'API lit.** Un calcul long tourne dans un flow Prefect (worker) ;
   les routes de l'API renvoient des résultats déjà calculés.
6. **Pas de SQL dans les routes ni dans les flows.** Les requêtes sont dans
   `db/repositories/` (Python) ou dans les repositories Spring (Java).
7. **Une migration poussée ne se modifie jamais.** On en crée une nouvelle (guide 10).
8. **Aucun secret dans le code.** Mots de passe et clés vont dans `.env`, qui n'est jamais
   envoyé sur GitHub. `.env.example` ne contient que des valeurs d'exemple.
9. **Tout ce qui est affiché est en français.** Les noms de variables et de fonctions sont en anglais.

## Les branches

`main` contient toujours une version qui marche. On n'y écrit jamais directement :
chaque tâche a sa branche, puis une pull request.

GitHub ne peut pas bloquer les push sur `main` pour un dépôt privé gratuit. C'est donc votre Git qui
le fait, avec un petit script versionné dans `.githooks/`. Activez-le **une fois**, juste après le
clone :

```
git config core.hooksPath .githooks
```

Un `git push` vers `main` est alors refusé avec un message qui explique quoi faire. Les fusions
se font sur GitHub, par le bouton de la pull request.

Nom d'une branche : `lot<numéro>/<sujet-court>`, par exemple `lot2/arbre-de-decision`.

```
git switch main
git pull
git switch -c lot2/arbre-de-decision
```

- `git switch main` : revenir sur la branche principale.
- `git pull` : récupérer le travail des autres.
- `git switch -c …` : créer sa branche et s'y placer.

Pendant le travail, on enregistre souvent :

```
git add -A
git commit -m "Arbre de décision : fabrique et réglages"
git push -u origin lot2/arbre-de-decision
```

Le `-u origin …` n'est utile qu'au premier push de la branche ; ensuite `git push` suffit.

### Les messages de commit

- En français, une phrase courte qui dit ce que le commit fait :
  `Ajoute l'imputation par la médiane`, pas `modifs` ni `fix`.
- Un commit = un sujet. Deux sujets différents, deux commits.

### Rester à jour avec main

Si `main` a avancé pendant que vous travailliez :

```
git switch main
git pull
git switch lot2/arbre-de-decision
git merge main
```

En cas de conflit, VS Code montre les deux versions dans le fichier. Gardez la bonne, enregistrez,
puis `git add -A` et `git commit`. En cas de doute, demandez au responsable de l'autre lot.

## Les pull requests

Sur GitHub, après le premier push de la branche : bouton **Compare & pull request**.

Dans la description :

- ce que fait la pull request, en deux ou trois lignes ;
- comment le vérifier (une page à ouvrir, une commande à lancer) ;
- les dossiers d'autres lots touchés, s'il y en a.

Une pull request est fusionnée quand :

1. les vérifications de GitHub sont vertes (onglet **Checks**) ;
2. une autre personne l'a relue et approuvée ;
3. elle est fusionnée avec **Squash and merge** : un seul commit propre arrive dans `main`.

GitHub laisse techniquement fusionner sans ces conditions sur un dépôt privé gratuit : c'est une
règle d'équipe, à respecter même quand on est pressé. Personne ne fusionne sa propre pull request
sans relecture.

Après la fusion, on supprime la branche (bouton proposé par GitHub), puis chez soi :

```
git switch main
git pull
```

## Avant d'ouvrir une pull request

- [ ] Les tests passent chez moi (`docs/guides/03_ecrire_et_lancer_les_tests.md`).
- [ ] J'ai ajouté au moins un test pour ce que j'ai codé.
- [ ] Si j'ai changé une route ou un schéma de ml-service : contrats régénérés (`contracts/README.md`).
- [ ] Si j'ai codé un algorithme : `implemented=True` et plus de `NotImplementedYet` dedans.
- [ ] Aucun fichier `.env`, mot de passe ou gros fichier de données dans le commit.
- [ ] Si mon travail change une façon de faire : le guide concerné est mis à jour.

## Où poser une question

Dans une **issue** GitHub, avec le libellé du lot : la réponse reste visible pour toute l'équipe.
Pour un blocage urgent, prévenez aussi le responsable du lot concerné.


## Travailler sur les agents (agent-service)

- Les agents sont dans `agent-service/` (Python, LangGraph), pas dans le backend Java. Le
  backend (`backend/.../agent/`) ne fait que relayer la question avec l'utilisateur et son rôle.
- Une tâche d'agent = une branche `lot6/<sujet>` et une PR, comme le reste.
- Avant la PR : `docker compose exec agent-service pytest -q` et
  `docker compose exec agent-service ruff check .` doivent passer.
- Les tests n'appellent jamais un vrai LLM ni le réseau : faux LLM et faux ml-service
  (voir `agent-service/tests/`).
- Les clés des LLM restent dans `.env`. Une clé poussée par erreur sur GitHub doit être
  supprimée et recréée tout de suite sur le site du fournisseur.
- La CI compte maintenant **5 jobs**, dont « agent-service (ruff, pytest) » : tous doivent être
  verts avant la fusion.
- Guide pas à pas : `docs/guides/13_ajouter_un_agent.md`.
