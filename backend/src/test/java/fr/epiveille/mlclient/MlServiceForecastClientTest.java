package fr.epiveille.mlclient;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.method;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.requestTo;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withStatus;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withSuccess;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.http.HttpMethod;
import org.springframework.http.HttpStatusCode;
import org.springframework.http.MediaType;
import org.springframework.test.web.client.MockRestServiceServer;
import org.springframework.web.client.RestClient;
import org.springframework.web.server.ResponseStatusException;

/** GET /forecasts et /forecasts/history de ml-service, contre un faux ml-service. */
class MlServiceForecastClientTest {

    private MockRestServiceServer server;
    private MlServiceClient client;

    @BeforeEach
    void setUp() {
        RestClient.Builder builder = RestClient.builder();
        server = MockRestServiceServer.bindTo(builder).build();
        client = new MlServiceClient(builder, "http://ml-service:8000");
    }

    @Test
    void forecastsAreFilteredAndReadWithoutPhase() {
        server.expect(requestTo("http://ml-service:8000/forecasts?region=84&horizon=1"))
            .andExpect(method(HttpMethod.GET))
            .andRespond(withSuccess("""
                [{"regionCode": "84", "regionName": "Auvergne-Rhône-Alpes",
                  "originWeek": "2026-S52", "week": "2026-S53", "horizonWeeks": 1,
                  "value": 1200.5, "lower": 900.0, "upper": 1500.0, "phase": null,
                  "modelVersion": "lightgbm_quantile"}]
                """, MediaType.APPLICATION_JSON));

        assertThat(client.forecasts("84", 1)).containsExactly(new Forecast(
            "84", "Auvergne-Rhône-Alpes", "2026-S52", "2026-S53", 1,
            1200.5, 900.0, 1500.0, null, "lightgbm_quantile"));
        server.verify();
    }

    @Test
    void filtersAreOptional() {
        server.expect(requestTo("http://ml-service:8000/forecasts"))
            .andRespond(withSuccess("[]", MediaType.APPLICATION_JSON));

        assertThat(client.forecasts(null, null)).isEmpty();
        server.verify();
    }

    @Test
    void historyIsRequestedForOneRegion() {
        server.expect(requestTo("http://ml-service:8000/forecasts/history?region=84&weeks=20"))
            .andRespond(withSuccess("""
                [{"regionCode": "84", "week": "2026-S52", "value": 1100.0}]
                """, MediaType.APPLICATION_JSON));

        assertThat(client.forecastHistory("84", 20))
            .containsExactly(new ObservedWeek("84", "2026-S52", 1100.0));
        server.verify();
    }

    @Test
    void unknownRegionIsRelayedWithItsMessage() {
        server.expect(requestTo("http://ml-service:8000/forecasts?region=99"))
            .andRespond(withStatus(HttpStatusCode.valueOf(422))
                .contentType(MediaType.APPLICATION_JSON)
                .body("{\"detail\": \"region : code de région inconnu (99).\"}"));

        assertThatThrownBy(() -> client.forecasts("99", null))
            .isInstanceOfSatisfying(ResponseStatusException.class, error -> {
                assertThat(error.getStatusCode().value()).isEqualTo(422);
                assertThat(error.getReason()).isEqualTo("region : code de région inconnu (99).");
            });
    }
}
