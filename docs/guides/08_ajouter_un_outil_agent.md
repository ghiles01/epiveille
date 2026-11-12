# 08 · Ajouter un outil à l'agent

L'assistant (lot 5) répond aux questions en langage naturel. Le modèle de langage (LLM) ne calcule
rien et ne connaît aucun chiffre : il **choisit des outils**, le backend les exécute, puis le LLM
rédige la réponse à partir de leurs résultats.

```
question -> LLM choisit un outil -> le backend l'exécute -> résultat -> LLM rédige la réponse
```

Le code est dans `backend/src/main/java/fr/epiveille/agent/` :

| Fichier | Rôle |
|---|---|
| `AgentService.java` | La boucle : envoyer la question, exécuter les outils demandés, renvoyer la réponse |
| `llm/LlmClient.java` | L'accès au LLM. Deux versions prévues : Groq (en ligne) ou un modèle local, choisi par `LLM_PROVIDER` dans `.env` |
| `tools/` | Les outils, une classe par groupe (`package-info.java` en donne la liste prévue) |
| `ChatController.java` | La route `POST /api/chat` |

## La règle

**Un outil appelle un service qui existe déjà** (`MlServiceClient`, un repository, un autre service
du backend). Il ne recalcule rien lui-même et n'écrit pas de SQL. Ainsi, l'agent donne exactement
les mêmes chiffres que les pages de l'interface.

## La forme d'un outil (convention proposée)

Le lot 5 fixe la forme définitive en codant `AgentService`. Point de départ :

```java
package fr.epiveille.agent.tools;

/** Un outil que le LLM peut demander. */
public interface AgentTool {

    /** Nom donné au LLM, en snake_case : obtenir_prevision. */
    String name();

    /** Ce que fait l'outil et quand s'en servir. Le LLM choisit à partir de ce texte. */
    String description();

    /** Les arguments attendus, au format JSON Schema. */
    Map<String, Object> parameters();

    /** Exécute l'outil pour l'utilisateur donné. Le résultat est renvoyé au LLM en JSON. */
    Object call(Map<String, Object> arguments, String userEmail);
}
```

Exemple :

```java
@Component
public class ForecastTools implements AgentTool {

    private final MlServiceClient ml;

    public ForecastTools(MlServiceClient ml) {
        this.ml = ml;
    }

    @Override
    public String name() {
        return "obtenir_prevision";
    }

    @Override
    public String description() {
        return "Prévision de la grippe à 1 et 2 semaines pour une région, avec son intervalle "
            + "d'incertitude, la semaine des données et la version du modèle.";
    }

    @Override
    public Map<String, Object> parameters() {
        return Map.of(
            "type", "object",
            "properties", Map.of(
                "region", Map.of("type", "string", "description", "Code INSEE de la région, par exemple 84")),
            "required", List.of("region"));
    }

    @Override
    public Object call(Map<String, Object> arguments, String userEmail) {
        return ml.forecasts((String) arguments.get("region"));
    }
}
```

Avec `@Component`, Spring trouve tous les outils seul : `AgentService` reçoit
`List<AgentTool> tools` dans son constructeur et les présente au LLM.

## Les garde-fous

À respecter dans chaque outil et dans le message système du LLM (`AgentService`) :

- aucun chiffre qui ne vient pas d'un outil ;
- toujours citer la semaine des données et la version du modèle ;
- toujours dire l'incertitude (intervalle de la prévision) ;
- un outil qui **modifie** quelque chose (`creer_alerte`) vérifie le rôle de `userEmail` et
  prépare une proposition qu'un expert valide ; il n'agit jamais seul ;
- les requêtes SQL passent par `query/SqlGuard.java` et le compte en lecture seule, jamais par
  une connexion normale ;
- le code Python s'exécute dans le `sandbox`, jamais dans le backend ni dans ml-service.

## La clé du LLM

Dans `.env` : `LLM_PROVIDER=groq`, `GROQ_API_KEY=` votre clé, `GROQ_MODEL=` le modèle.
La clé ne va **jamais** dans le code ni sur GitHub. Sur GitHub, les tests n'appellent jamais le
vrai LLM : ils utilisent un faux `LlmClient`.

## Tester

L'outil se teste sans LLM et sans ml-service :

```java
class ForecastToolsTest {

    @Test
    void forwardsTheRegionToMlService() {
        MlServiceClient ml = mock(MlServiceClient.class);
        given(ml.forecasts("84")).willReturn(List.of());

        new ForecastTools(ml).call(Map.of("region", "84"), "user@epiveille.local");

        verify(ml).forecasts("84");
    }
}
```

La boucle de l'agent se teste avec un faux `LlmClient` qui renvoie des réponses écrites à l'avance
(« appelle obtenir_prevision avec region=84 », puis le texte final).
