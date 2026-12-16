# 03 · Écrire et lancer les tests

Un test est un petit programme qui vérifie que le code fait ce qu'il doit. Il protège votre travail :
si quelqu'un le casse plus tard, un test échoue et le dit.

## Lancer les tests

Plateforme démarrée (`docker compose up -d`) :

| Partie | Commande | Durée |
|---|---|---|
| ml-service, tous les tests | `docker compose exec ml-service pytest` | ~15 s |
| ml-service, sans les tests lents | `docker compose exec ml-service pytest -m "not slow"` | ~5 s |
| ml-service, un fichier | `docker compose exec ml-service pytest tests/test_registry.py` | |
| ml-service, les tests dont le nom contient un mot | `docker compose exec ml-service pytest -k forest` | |
| ml-service, présentation du code | `docker compose exec ml-service ruff check .` puis `ruff format .` | |
| backend, tous les tests | `docker compose run --rm backend-tests` | 1 à 2 min (5 la première fois) |
| backend, une classe de test | `docker compose run --rm backend-tests mvn -B test -Dtest=AuthControllerTest` | |
| frontend, vérification | `docker compose exec frontend npm run lint` | |
| frontend, construction complète | `docker compose exec frontend npm run build` | |

`ruff format .` **corrige** la présentation du code (espaces, longueur des lignes).
`ruff check --fix .` corrige ce qui peut l'être automatiquement, comme l'ordre des imports.

## Lire le résultat

**pytest** : une ligne par fichier, un point par test réussi, `F` pour un échec. À la fin :
`90 passed` ou `1 failed, 89 passed`. Pour un échec, pytest montre la ligne du test qui a échoué
et les valeurs comparées (`assert 422 == 501`).

**Maven** : chercher `Tests run: 27, Failures: 0, Errors: 0` et `BUILD SUCCESS`. En cas d'échec,
le résumé `[ERROR] Failures:` donne le nom du test et la ligne. `Failures` : un résultat n'est pas
celui attendu. `Errors` : le test a planté (exception).

## Sur GitHub

À chaque push sur `main` et dans chaque pull request, GitHub lance toutes ces vérifications
(fichier `.github/workflows/ci.yml`) :

| Vérification | Ce qu'elle fait |
|---|---|
| ml-service | `ruff check`, `ruff format --check`, `pytest` |
| backend | `mvn verify`, avec une vraie base PostgreSQL vide |
| frontend | `npm run lint`, `npm run build`, types générés à jour avec le contrat |
| docker-compose.yml | le fichier est valide |

Résultat dans l'onglet **Actions** du dépôt, ou en bas de la pull request. Une croix rouge :
cliquez dessus, puis sur l'étape en rouge, et descendez jusqu'aux lignes `FAILED` ou `[ERROR]`.

Une pull request ne se fusionne que si tout est vert.

## Écrire un test Python

Les tests sont dans `ml-service/tests/`, un fichier `test_<sujet>.py` par sujet. Chaque fonction
dont le nom commence par `test_` est un test.

```python
from epiveille_ml.core import registry


def test_decision_tree_respects_max_depth():  # une fois l'arbre de décision codé
    model = registry.create("classification", "decision_tree", max_depth=3)
    assert model.max_depth == 3
```

Outils prêts à l'emploi (`tests/conftest.py`) : il suffit de les mettre en paramètre du test.

| Nom | Donne |
|---|---|
| `client` | L'API de ml-service, sans serveur : `client.post("/training", json={...})` |
| `tracking` | Remplace MLflow ; `tracking.calls` contient ce qui aurait été enregistré |
| `settings_env` | Change une variable d'environnement : `settings_env("MLFLOW_TRACKING_URI", "...")` |
| `monkeypatch`, `tmp_path` | Outils de pytest : remplacer une fonction, dossier temporaire |

Règles :

- un test ne dépend ni de la base, ni d'Internet, ni de MLflow : utilisez des petits tableaux
  écrits dans le test (`pd.DataFrame({...})`), les jeux `demo:…`, ou des fichiers d'exemple
  rangés dans `tests/data/` ;
- un test lent (plus d'une seconde) est marqué `@pytest.mark.slow` ;
- pour vérifier une erreur : `with pytest.raises(DataValidationError, match="manquantes"):`.

Exemples complets : `tests/test_training.py`, `tests/test_api.py`.

## Écrire un test Java

Les tests sont dans `backend/src/test/java/fr/epiveille/`, dans le même dossier que la classe
testée. Le plus courant : tester une route sans démarrer le serveur. Modèle à copier, avec ses
lignes `import` : `training/TrainingControllerTest.java`.

```java
@WebMvcTest(AlertController.class)
@Import(SecurityConfig.class)
class AlertControllerTest {

    @Autowired
    private WebApplicationContext context;

    private MockMvc mvc;

    @BeforeEach
    void setUp() {
        mvc = MockMvcBuilders.webAppContextSetup(context).apply(springSecurity()).build();
    }

    @Test
    void userCannotDecide() throws Exception {
        mvc.perform(post("/api/alerts/1/decision")
                .with(TestUsers.user())
                .contentType(MediaType.APPLICATION_JSON)
                .content("{\"decision\": \"VALIDATED\"}"))
            .andExpect(status().isForbidden());
    }
}
```

- `@WebMvcTest(X.class)` ne charge que la route X ; `@Import(SecurityConfig.class)` ajoute les
  vraies règles de sécurité.
- `TestUsers.user()`, `.expert()`, `.admin()` : un utilisateur connecté avec ce rôle.
- Ce dont la route a besoin (un repository, `MlServiceClient`) se remplace par un faux :
  `@MockitoBean private MlServiceClient ml;` puis `given(ml.train(any())).willReturn(...)`.

## Le contrat de l'API

Si vous changez une route ou un schéma de ml-service, trois tests vous le rappellent :
`test_contract.py`, `MlServiceContractTest` et la vérification des types du frontend.
La marche à suivre est dans `contracts/README.md`.


## Tests d'agent-service

    docker compose exec agent-service pytest -q
    docker compose exec agent-service ruff check .
    docker compose exec agent-service ruff format .

Les tests n'utilisent ni vrai LLM ni réseau : un faux LLM renvoie des réponses préparées, et un
faux ml-service (httpx.MockTransport) répond aux outils. Exemple dans `agent-service/tests/`.
