package fr.epiveille.mlclient;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.content;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.method;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.requestTo;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withStatus;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withSuccess;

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

/** POST /explain de ml-service, contre un faux ml-service (sans réseau). */
class MlServiceExplainClientTest {

    private MockRestServiceServer server;
    private MlServiceClient client;

    @BeforeEach
    void setUp() {
        RestClient.Builder builder = RestClient.builder();
        server = MockRestServiceServer.bindTo(builder).build();
        client = new MlServiceClient(builder, "http://ml-service:8000");
    }

    @Test
    void explanationIsRequestedAndReadAsIs() {
        server.expect(requestTo("http://ml-service:8000/explain"))
            .andExpect(method(HttpMethod.POST))
            .andExpect(content().json("""
                {"modelId": "run-1", "method": "dice", "params": {"immutable": "age"}}
                """))
            .andRespond(withSuccess("""
                {"modelId": "run-1", "method": "dice", "family": "classification",
                 "algorithm": "svm", "target": "hospitalise", "rows": 1,
                 "features": ["age", "fievre"], "sample": [{"age": 70, "fievre": 39.5}],
                 "actual": ["oui"],
                 "result": {"method": "dice", "rows": [{"position": 0, "prediction": "oui",
                   "counterfactuals": [{"prediction": "non", "distance": 1.2,
                     "changes": [{"feature": "fievre", "from": 39.5, "to": 37.2}]}]}]}}
                """, MediaType.APPLICATION_JSON));

        ExplainResult result = client.explain(
            new ExplainRequest("run-1", "dice", Map.of("immutable", "age"), null));

        assertThat(result.features()).containsExactly("age", "fievre");
        assertThat(result.actual()).isEqualTo(List.of("oui"));
        assertThat(result.result()).containsEntry("method", "dice");
        server.verify();
    }

    @Test
    void unknownModelIsRelayedWithItsMessage() {
        server.expect(requestTo("http://ml-service:8000/explain"))
            .andRespond(withStatus(HttpStatusCode.valueOf(404))
                .contentType(MediaType.APPLICATION_JSON)
                .body("{\"detail\": \"Modèle run-9 introuvable dans MLflow.\"}"));

        assertThatThrownBy(() -> client.explain(new ExplainRequest("run-9", "shap", Map.of(), 10)))
            .isInstanceOfSatisfying(ResponseStatusException.class, error -> {
                assertThat(error.getStatusCode().value()).isEqualTo(404);
                assertThat(error.getReason()).isEqualTo("Modèle run-9 introuvable dans MLflow.");
            });
    }
}
