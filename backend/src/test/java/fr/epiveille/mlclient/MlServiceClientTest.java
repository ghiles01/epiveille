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

import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.Map;
import java.util.concurrent.atomic.AtomicReference;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.http.HttpMethod;
import org.springframework.http.HttpStatusCode;
import org.springframework.http.MediaType;
import org.springframework.mock.http.client.MockClientHttpRequest;
import org.springframework.mock.web.MockMultipartFile;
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

    /** Le client réel doit envoyer le fichier sans demander de bascule vers HTTP/2. */
    @Test
    void uploadDoesNotRequestProtocolUpgrade() throws IOException {
        var local = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
        var upgrade = new AtomicReference<String>();
        var body = new AtomicReference<String>();
        local.createContext("/datasets", exchange -> {
            try (exchange) {
                upgrade.set(exchange.getRequestHeaders().getFirst("Upgrade"));
                body.set(new String(exchange.getRequestBody().readAllBytes(), StandardCharsets.UTF_8));
                byte[] summary = """
                    {"id":12,"name":"age.csv","origin":"UPLOADED","latestVersion":1,"description":"Test"}
                    """.getBytes(StandardCharsets.UTF_8);
                exchange.getResponseHeaders().set("Content-Type", "application/json");
                exchange.sendResponseHeaders(201, summary.length);
                exchange.getResponseBody().write(summary);
            }
        });
        local.start();
        try {
            var actual = new MlServiceClient("http://127.0.0.1:" + local.getAddress().getPort());
            var file = new MockMultipartFile("file", "age.csv", "text/csv",
                "age\n25".getBytes(StandardCharsets.UTF_8));
            assertThat(actual.uploadDataset(file).id()).isEqualTo(12L);
            assertThat(upgrade.get()).isNull();
            assertThat(body.get()).contains("filename=\"age.csv\"", "age\n25");
        } finally {
            local.stop(0);
        }
    }

    /** Le multipart garde le nom du champ, le nom du classeur et ses octets. */
    @Test
    void uploadForwardsBinaryFileAndReadsSummary() {
        byte[] bytes = {80, 75, 3, 4, 0, -1, -128};
        var file = new MockMultipartFile("file", "patients.xlsx", "application/octet-stream", bytes);
        server.expect(requestTo("http://ml-service:8000/datasets"))
            .andExpect(method(HttpMethod.POST))
            .andExpect(content().contentTypeCompatibleWith(MediaType.MULTIPART_FORM_DATA))
            .andExpect(content().string(containsString("name=\"file\"; filename=\"patients.xlsx\"")))
            .andExpect(request -> assertThat(((MockClientHttpRequest) request).getBodyAsBytes())
                .containsSequence(bytes))
            .andRespond(withStatus(HttpStatusCode.valueOf(201))
                .contentType(MediaType.APPLICATION_JSON)
                .body("""
                    {"id":4257416113346783,"name":"patients.xlsx","origin":"UPLOADED",
                     "latestVersion":1,"description":"Jeu de données importé."}
                    """));

        assertThat(client.uploadDataset(file)).isEqualTo(new DatasetSummary(
            4257416113346783L, "patients.xlsx", DatasetSummary.Origin.UPLOADED, 1, "Jeu de données importé."));
        server.verify();
    }

    @Test
    void uploadRelaysValidationError() {
        var file = new MockMultipartFile("file", "vide.csv", "text/csv", new byte[0]);
        server.expect(requestTo("http://ml-service:8000/datasets"))
            .andRespond(withStatus(HttpStatusCode.valueOf(422))
                .contentType(MediaType.APPLICATION_JSON)
                .body("{\"detail\":\"Le fichier CSV est vide.\"}"));

        assertStatus(() -> client.uploadDataset(file), 422, "Le fichier CSV est vide.");
        server.verify();
    }

    /** Les noms de colonnes sont libres et le type détermine les statistiques présentes. */
    @Test
    void profileReadsMixedStatisticsAndWarnings() {
        server.expect(requestTo("http://ml-service:8000/datasets/5157122171726067/versions/2/profile"))
            .andExpect(method(HttpMethod.GET))
            .andRespond(withSuccess("""
                {
                  "profile":{"rowCount":2,"columnCount":3,"missingCount":1,"missingPercentage":16.667,
                    "duplicateRows":0,"columns":[
                      {"name":"age","type":"number","missingCount":1,"missingPercentage":50,
                       "uniqueCount":1,"duplicateCount":0},
                      {"name":"ville","type":"category","missingCount":0,"missingPercentage":0,
                       "uniqueCount":1,"duplicateCount":1},
                      {"name":"actif","type":"boolean","missingCount":0,"missingPercentage":0,
                       "uniqueCount":1,"duplicateCount":1}]},
                  "statistics":{
                    "age":{"type":"number","count":1,"mean":25,"median":25,"q1":25,"q3":25,
                      "min":25,"max":25,"std":null},
                    "ville":{"type":"category","count":2,"mode":["Lyon"],
                      "frequencies":[{"value":"Lyon","count":2,"percentage":100}]},
                    "actif":{"type":"boolean","count":2,"mode":["True"],
                      "frequencies":[{"value":"True","count":2,"percentage":100}]}},
                  "warnings":[{"type":"highMissing","column":"age","percentage":50,"message":"Manquants"}]
                }
                """, MediaType.APPLICATION_JSON));

        var result = client.profile(5157122171726067L, 2);
        assertThat(result.profile().columns().getFirst().missingCount()).isEqualTo(1);
        var age = (ProfileResult.NumericStatistics) result.statistics().get("age");
        assertThat(age.mean()).isEqualTo(25.0);
        assertThat(age.std()).isNull();
        var city = (ProfileResult.CategoricalStatistics) result.statistics().get("ville");
        assertThat(city.mode()).containsExactly("Lyon");
        assertThat(city.frequencies().getFirst().percentage()).isEqualTo(100.0);
        assertThat(result.statistics().get("actif").type()).isEqualTo("boolean");
        assertThat(result.warnings().getFirst().percentage()).isEqualTo(50.0);
        server.verify();
    }

    @Test
    void profileRelaysMissingVersion() {
        server.expect(requestTo("http://ml-service:8000/datasets/12/versions/3/profile"))
            .andRespond(withStatus(HttpStatusCode.valueOf(404))
                .contentType(MediaType.APPLICATION_JSON)
                .body("{\"detail\":\"Version introuvable.\"}"));
        assertStatus(() -> client.profile(12, 3), 404, "Version introuvable.");
        server.verify();
    }

    @Test
    void profileReportsUnavailableService() {
        server.expect(requestTo("http://ml-service:8000/datasets/12/versions/1/profile"))
            .andRespond(request -> {
                throw new IOException("Connexion refusée");
            });
        assertStatus(() -> client.profile(12, 1), 502, "Le service de calcul ne répond pas.");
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
