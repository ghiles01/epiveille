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
import java.util.Collections;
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
        Map.of("n_estimators", 50), null, null, "user@epiveille.local");

    private MockRestServiceServer server;
    private MlServiceClient client;

    private static final String VERSION = "http://ml-service:8000/datasets/12/versions/2";

    @BeforeEach
    void setUp() {
        RestClient.Builder builder = RestClient.builder();
        server = MockRestServiceServer.bindTo(builder).build();
        client = new MlServiceClient(builder, "http://ml-service:8000");
    }

    @Test
    void filteredRequestsPreserveSelectionAndColumnNames() {
        var filters = new FilterRequest(List.of(
            Map.of("column", "région", "operator", "in", "values", List.of("01", "84")),
            Map.of("column", "âge", "operator", "between", "min", 0),
            Map.of("column", "actif", "operator", "equals", "value", false)));
        for (String path : List.of("/profile", "/charts?kind=map&x=r%C3%A9gion&y=a%26b",
                "/charts?kind=bar&x=x", "/correlations?method=spearman",
                "/correlations/target?target=taux%20%2B%20%25")) {
            server.expect(requestTo(VERSION + path))
                .andExpect(method(HttpMethod.POST))
                .andExpect(content().json("""
                    {"filters":[{"column":"région","operator":"in","values":["01","84"]},
                      {"column":"âge","operator":"between","min":0},
                      {"column":"actif","operator":"equals","value":false}]}
                    """))
                .andRespond(withStatus(HttpStatusCode.valueOf(422)).contentType(MediaType.APPLICATION_JSON)
                    .body("{\"detail\":\"Filtre invalide.\"}"));
        }
        assertStatus(() -> client.filteredProfile(12, 2, filters), 422, "Filtre invalide.");
        assertStatus(() -> client.filteredChart(12, 2, "map", "région", "a&b", filters), 422, "Filtre invalide.");
        assertStatus(() -> client.filteredChart(12, 2, "bar", "x", null, filters), 422, "Filtre invalide.");
        assertStatus(() -> client.filteredCorrelations(12, 2, "spearman", filters), 422, "Filtre invalide.");
        assertStatus(() -> client.filteredTarget(12, 2, "taux + %", filters), 422, "Filtre invalide.");
        server.verify();
    }

    @Test
    void filteredChartReturnsRegionCodes() {
        var filters = new FilterRequest(List.of());
        server.expect(requestTo(VERSION + "/charts?kind=map&x=region&y=value"))
            .andExpect(method(HttpMethod.POST)).andExpect(content().json("{\"filters\":[]}"))
            .andRespond(withSuccess("""
                {"kind":"map","x":"region","y":"value","data":[{"regionCode":"01","value":42}]}
                """, MediaType.APPLICATION_JSON));
        assertThat(client.filteredChart(12, 2, "map", "region", "value", filters))
            .isEqualTo(new ChartResult.RegionMap("map", "region", "value",
                List.of(new ChartResult.RegionValue("01", 42))));
        server.verify();
    }

    @Test
    void modelsAndPromotionAreRelayedToMlService() {
        server.expect(requestTo("http://ml-service:8000/models"))
            .andExpect(method(HttpMethod.GET))
            .andRespond(withSuccess("""
                [{"name":"atelier-classification-random_forest","kind":"classification",
                  "championVersion":2,"challengerVersion":3,"metric":"accuracy",
                  "championScore":0.91,"challengerScore":0.96}]
                """, MediaType.APPLICATION_JSON));
        server.expect(requestTo("http://ml-service:8000/models/atelier-classification-random_forest/promote?version=3"))
            .andExpect(method(HttpMethod.POST))
            .andRespond(withSuccess("""
                {"name":"atelier-classification-random_forest","version":3,"runId":"run-3",
                 "source":"runs:/run-3/model","status":"READY",
                 "aliases":{"challenger":"3","champion":"3"},
                 "metrics":{"accuracy":0.96},"tags":{"family":"classification"}}
                """, MediaType.APPLICATION_JSON));

        assertThat(client.models()).containsExactly(new ModelSummary(
            "atelier-classification-random_forest", "classification", 2, 3, "accuracy", 0.91, 0.96));
        assertThat(client.promote("atelier-classification-random_forest", 3))
            .isEqualTo(new RegisteredModelVersion(
                "atelier-classification-random_forest", 3, "run-3", "runs:/run-3/model", "READY",
                Map.of("challenger", "3", "champion", "3"), Map.of("accuracy", 0.96),
                Map.of("family", "classification")));
        server.verify();
    }

    @Test
    void promotionErrorsAreRelayedWithTheirStatusAndMessage() {
        server.expect(requestTo("http://ml-service:8000/models/missing/promote?version=4"))
            .andExpect(method(HttpMethod.POST))
            .andRespond(withStatus(HttpStatusCode.valueOf(404))
                .contentType(MediaType.APPLICATION_JSON)
                .body("{\"detail\":\"Modèle ou version inconnue : missing v4\"}"));

        assertStatus(() -> client.promote("missing", 4), 404, "Modèle ou version inconnue : missing v4");
        server.verify();
    }

    /** Vérifie le contrat JSON propre à chaque graphique et l'absence de y si inutile. */
    @Test
    void chartsAreReadByKind() {
        expectChart("histogram", false, """
            [{"lower":0,"upper":10,"count":3}]""");
        expectChart("boxplot", false, """
            {"q1":1,"median":2,"q3":3,"iqr":2,"lowerWhisker":0,"upperWhisker":5,"outliers":[10]}""");
        expectChart("bar", false, """
            [{"label":"Paris","count":2,"percentage":50}]""");
        expectChart("scatter", true, """
            [{"x":1.5,"y":2.5}]""");
        expectChart("timeseries", true, """
            [{"x":"2026-S47","y":109}]""");
        expectChart("map", true, """
            [{"regionCode":"01","value":42}]""");

        assertThat(client.chart(12, 2, "histogram", "x", null)).isEqualTo(
            new ChartResult.Histogram("histogram", "x", null, List.of(new ChartResult.HistogramBin(0, 10, 3))));
        assertThat(client.chart(12, 2, "boxplot", "x", null)).isEqualTo(
            new ChartResult.Boxplot("boxplot", "x", null, new ChartResult.BoxplotData(1, 2, 3, 2, 0, 5, List.of(10.))));
        assertThat(client.chart(12, 2, "bar", "x", null)).isEqualTo(
            new ChartResult.BarChart("bar", "x", null, List.of(new ChartResult.Bar("Paris", 2, 50))));
        assertThat(client.chart(12, 2, "scatter", "x", "y")).isEqualTo(
            new ChartResult.Scatter("scatter", "x", "y", List.of(new ChartResult.ScatterPoint(1.5, 2.5))));
        assertThat(client.chart(12, 2, "timeseries", "x", "y")).isEqualTo(
            new ChartResult.TimeSeries("timeseries", "x", "y", List.of(new ChartResult.TimePoint("2026-S47", 109))));
        assertThat(client.chart(12, 2, "map", "x", "y")).isEqualTo(
            new ChartResult.RegionMap("map", "x", "y", List.of(new ChartResult.RegionValue("01", 42))));
        server.verify();
    }

    private void expectChart(String kind, boolean twoAxes, String data) {
        String path = VERSION + "/charts?kind=" + kind + "&x=x" + (twoAxes ? "&y=y" : "");
        String body = """
            {"kind":"%s","x":"x","y":%s,"data":%s}
            """.formatted(kind, twoAxes ? "\"y\"" : "null", data);
        server.expect(requestTo(path)).andExpect(method(HttpMethod.GET))
            .andRespond(withSuccess(body, MediaType.APPLICATION_JSON));
    }

    @Test
    void chartEncodesColumnNamesAndRelaysErrors() {
        server.expect(requestTo(VERSION + "/charts?kind=scatter&x=%C3%A2ge%20%2B&y=a%26b"))
            .andRespond(withStatus(HttpStatusCode.valueOf(422)).contentType(MediaType.APPLICATION_JSON)
                .body("""
                    {"detail":"Colonne introuvable."}"""));
        assertStatus(() -> client.chart(12, 2, "scatter", "âge +", "a&b"), 422, "Colonne introuvable.");
        server.verify();
    }

    @Test
    void matrixPreservesNullAndCounts() {
        server.expect(requestTo(VERSION + "/correlations?method=spearman"))
            .andExpect(method(HttpMethod.GET))
            .andRespond(withSuccess("""
                {"method":"spearman","columns":["a","b"],"matrix":[[1,null],[null,1]],"counts":[[3,1],[1,3]]}
                """, MediaType.APPLICATION_JSON));
        var result = client.correlations(12, 2, "spearman");
        assertThat(result.method()).isEqualTo("spearman");
        assertThat(result.columns()).containsExactly("a", "b");
        assertThat(result.matrix().getFirst()).containsExactly(1., null);
        assertThat(result.counts().getFirst()).containsExactly(3L, 1L);
        server.verify();
    }

    @Test
    void targetEncodesReservedCharacters() {
        server.expect(requestTo(VERSION + "/correlations/target?target=taux%20%2B%20%25"))
            .andExpect(method(HttpMethod.GET))
            .andRespond(withSuccess("""
                {"target":"taux + %","method":"pearson","correlations":{"taux_sos":0.821}}
                """, MediaType.APPLICATION_JSON));
        assertThat(client.targetCorrelations(12, 2, "taux + %"))
            .isEqualTo(new TargetCorrelations("taux + %", "pearson", Map.of("taux_sos", 0.821)));
        server.verify();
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
    void previewPreservesRecipeAndMixedCells() {
        var step = new PreviewRequest.Step("impute", Map.of("columns", "âge", "strategy", "median"));
        var request = new PreviewRequest(12L, 2, new PreviewRequest.Recipe(List.of(step)), 1);
        server.expect(requestTo("http://ml-service:8000/preprocessing/preview"))
            .andExpect(method(HttpMethod.POST))
            .andExpect(content().json("""
                {"datasetId":12,"version":2,"rows":1,"recipe":{"steps":[
                  {"key":"impute","params":{"columns":"âge","strategy":"median"}}]}}
                """))
            .andRespond(withSuccess("""
                {"before":{"rowCount":3,"columnCount":3,"missingCount":1,
                           "columns":["âge","code","actif"],"rows":[[null,"01",true]]},
                 "after":{"rowCount":3,"columnCount":3,"missingCount":0,
                          "columns":["âge","code","actif"],"rows":[[25.5,"01",true]]}}
                """, MediaType.APPLICATION_JSON));

        var result = client.preview(request);
        assertThat(result.before().missingCount()).isEqualTo(1);
        assertThat(result.before().rows().getFirst()).containsExactly(null, "01", true);
        assertThat(result.after().columns()).containsExactly("âge", "code", "actif");
        assertThat(result.after().rows().getFirst()).containsExactly(25.5, "01", true);
        server.verify();
    }

    @Test
    void previewKeepsNullValuesInsideParams() {
        var step = new PreviewRequest.Step("impute", Collections.singletonMap("columns", null));
        var request = new PreviewRequest(12L, 1, new PreviewRequest.Recipe(List.of(step)), 3);
        server.expect(requestTo("http://ml-service:8000/preprocessing/preview"))
            .andExpect(content().json("""
                {"datasetId":12,"version":1,"rows":3,"recipe":{"steps":[
                  {"key":"impute","params":{"columns":null}}]}}
                """))
            .andRespond(withSuccess("""
                {"before":{"rowCount":1,"columnCount":1,"missingCount":0,"columns":["x"],"rows":[[1]]},
                 "after":{"rowCount":1,"columnCount":1,"missingCount":0,"columns":["x"],"rows":[[1]]}}
                """, MediaType.APPLICATION_JSON));
        client.preview(request);
        server.verify();
    }

    @Test
    void previewLeavesDefaultsToPythonAndRelaysValidationErrors() {
        var recipe = new PreviewRequest.Recipe(List.of(new PreviewRequest.Step("scale", null)));
        var request = new PreviewRequest(12L, 1, recipe, null);
        server.expect(requestTo("http://ml-service:8000/preprocessing/preview"))
            .andExpect(content().string(not(containsString("rows"))))
            .andExpect(content().string(not(containsString("params"))))
            .andRespond(withStatus(HttpStatusCode.valueOf(422)).contentType(MediaType.APPLICATION_JSON)
                .body("""
                    {"detail":"Aucune colonne numérique."}
                    """));
        assertStatus(() -> client.preview(request), 422, "Aucune colonne numérique.");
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
