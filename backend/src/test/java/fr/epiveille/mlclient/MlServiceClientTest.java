package fr.epiveille.mlclient;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.hamcrest.Matchers.containsString;
import static org.hamcrest.Matchers.not;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.content;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.method;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.requestTo;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withStatus;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withSuccess;

import java.io.IOException;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.http.HttpMethod;
import org.springframework.http.HttpStatusCode;
import org.springframework.http.MediaType;
import org.springframework.test.web.client.MockRestServiceServer;
import org.springframework.web.client.RestClient;
import org.springframework.web.server.ResponseStatusException;

/** Traduction des réponses de ml-service, contre un faux ml-service (sans réseau). */
class MlServiceClientTest {

    private static final TrainingRequest REQUEST = new TrainingRequest(
        "classification", "random_forest", "demo:breast_cancer", "diagnostic",
        Map.of("n_estimators", 50), null, "user@epiveille.local");

    private MockRestServiceServer server;
    private MlServiceClient client;

    @BeforeEach
    void setUp() {
        RestClient.Builder builder = RestClient.builder();
        server = MockRestServiceServer.bindTo(builder).build();
        client = new MlServiceClient(builder, "http://ml-service:8000");
    }

    @Test
    void algorithmsAreRead() {
        server.expect(requestTo("http://ml-service:8000/algorithms?family=classification"))
            .andExpect(method(HttpMethod.GET))
            .andRespond(withSuccess("""
                [{"family": "classification", "key": "random_forest", "label": "Forêt aléatoire",
                  "description": "", "implemented": true, "champAjouteCotePython": 1,
                  "params": [{"name": "n_estimators", "type": "int", "defaultValue": 200,
                              "label": "Nombre d'arbres", "min": 10.0, "max": 2000.0,
                              "choices": [], "help": ""}]}]
                """, MediaType.APPLICATION_JSON));

        List<AlgorithmInfo> algorithms = client.algorithms("classification");

        assertThat(algorithms).singleElement().satisfies(algorithm -> {
            assertThat(algorithm.implemented()).isTrue();
            assertThat(algorithm.params().getFirst().min()).isEqualTo(10.0);
        });
        server.verify();
    }

    @Test
    void emptyFieldsAreNotSent() {
        // testSize vaut null : il n'est pas envoyé, ml-service applique sa valeur par défaut.
        server.expect(requestTo("http://ml-service:8000/training"))
            .andExpect(method(HttpMethod.POST))
            .andExpect(content().json("""
                {"family": "classification", "algorithm": "random_forest",
                 "dataset": "demo:breast_cancer", "target": "diagnostic",
                 "params": {"n_estimators": 50}, "requestedBy": "user@epiveille.local"}
                """))
            .andExpect(content().string(not(containsString("testSize"))))
            .andRespond(withSuccess(trainingResultJson(), MediaType.APPLICATION_JSON));

        TrainingResult result = client.train(REQUEST);

        assertThat(result.runId()).isEqualTo("run-1");
        assertThat(result.confusionMatrix().get(1).get(1)).isEqualTo(47);
        server.verify();
    }

    @Test
    void validationErrorIsRelayedWithItsMessage() {
        server.expect(requestTo("http://ml-service:8000/training"))
            .andRespond(withStatus(HttpStatusCode.valueOf(422))
                .contentType(MediaType.APPLICATION_JSON)
                .body("{\"detail\": \"testSize : trop grand\", \"errors\": []}"));

        assertStatus(() -> client.train(REQUEST), 422, "testSize : trop grand");
    }

    @Test
    void notImplementedIsRelayed() {
        server.expect(requestTo("http://ml-service:8000/training"))
            .andRespond(withStatus(HttpStatusCode.valueOf(501))
                .contentType(MediaType.APPLICATION_JSON)
                .body("{\"detail\": \"SVM : pas encore implémenté (lot 2).\"}"));

        assertStatus(() -> client.train(REQUEST), 501, "SVM : pas encore implémenté (lot 2).");
    }

    @Test
    void crashOfMlServiceBecomesBadGateway() {
        server.expect(requestTo("http://ml-service:8000/training"))
            .andRespond(withStatus(HttpStatusCode.valueOf(500)).body("Internal Server Error"));

        assertStatus(() -> client.train(REQUEST), 502, "Erreur du service de calcul : erreur 500");
    }

    @Test
    void unauthorizedFromMlServiceDoesNotLogTheUserOut() {
        server.expect(requestTo("http://ml-service:8000/training"))
            .andRespond(withStatus(HttpStatusCode.valueOf(401)));

        assertStatus(() -> client.train(REQUEST), 502, null);
    }

    @Test
    void unreachableMlServiceBecomesBadGateway() {
        server.expect(requestTo("http://ml-service:8000/training"))
            .andRespond(request -> {
                throw new IOException("Connexion refusée");
            });

        assertStatus(() -> client.train(REQUEST), 502, "Le service de calcul ne répond pas.");
    }

    private static void assertStatus(Runnable call, int status, String reason) {
        assertThatThrownBy(call::run)
            .isInstanceOfSatisfying(ResponseStatusException.class, error -> {
                assertThat(error.getStatusCode().value()).isEqualTo(status);
                if (reason != null) {
                    assertThat(error.getReason()).isEqualTo(reason);
                }
            });
    }

    private static String trainingResultJson() {
        return """
            {"runId": "run-1", "experiment": "atelier-classification", "trackingWarning": null,
             "family": "classification", "algorithm": "random_forest",
             "dataset": "demo:breast_cancer", "target": "diagnostic",
             "trainRows": 426, "testRows": 143,
             "metrics": {"accuracy": 0.96, "roc_auc": 0.99},
             "labels": ["bénigne", "maligne"], "confusionMatrix": [[90, 0], [6, 47]],
             "featureImportances": [{"feature": "worst perimeter", "importance": 0.15}],
             "durationSeconds": 1.5}
            """;
    }
}
