package fr.epiveille.explain;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.BDDMockito.given;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.springframework.security.test.web.servlet.setup.SecurityMockMvcConfigurers.springSecurity;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import fr.epiveille.config.SecurityConfig;
import fr.epiveille.mlclient.ExplainRequest;
import fr.epiveille.mlclient.ExplainResult;
import fr.epiveille.mlclient.MlServiceClient;
import fr.epiveille.support.TestUsers;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.webmvc.test.autoconfigure.WebMvcTest;
import org.springframework.context.annotation.Import;
import org.springframework.http.HttpStatusCode;
import org.springframework.http.MediaType;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;
import org.springframework.web.context.WebApplicationContext;
import org.springframework.web.server.ResponseStatusException;

/** Le backend transmet la demande d'explication à ml-service, pour un utilisateur connecté. */
@WebMvcTest(ExplainController.class)
@Import(SecurityConfig.class)
class ExplainControllerTest {

    private static final String REQUEST = """
        {"modelId": "run-123", "method": "shap", "params": {"interactions": false}, "rows": 5}
        """;

    @Autowired
    private WebApplicationContext context;

    @MockitoBean
    private MlServiceClient ml;

    private MockMvc mvc;

    @BeforeEach
    void setUp() {
        mvc = MockMvcBuilders.webAppContextSetup(context).apply(springSecurity()).build();
    }

    @Test
    void explainNeedsALoggedInUser() throws Exception {
        mvc.perform(post("/api/explain").contentType(MediaType.APPLICATION_JSON).content(REQUEST))
            .andExpect(status().isUnauthorized());
        verifyNoInteractions(ml);
    }

    @Test
    void requestIsForwardedAndResultReturnedAsIs() throws Exception {
        given(ml.explain(any())).willReturn(new ExplainResult(
            "run-123", "shap", "classification", "random_forest", "diagnostic", 1,
            List.of("mean radius"),
            List.<Map<String, Object>>of(Map.of("mean radius", 14.2)),
            List.<Object>of("maligne"),
            Map.<String, Object>of("algorithm", "tree", "global",
                List.of(Map.of("feature", "mean radius", "meanAbsShap", 0.12)))));

        mvc.perform(post("/api/explain")
                .with(TestUsers.user())
                .contentType(MediaType.APPLICATION_JSON)
                .content(REQUEST))
            .andExpect(status().isOk())
            .andExpect(jsonPath("$.modelId").value("run-123"))
            .andExpect(jsonPath("$.actual[0]").value("maligne"))
            .andExpect(jsonPath("$.result.algorithm").value("tree"))
            .andExpect(jsonPath("$.result.global[0].meanAbsShap").value(0.12));

        ArgumentCaptor<ExplainRequest> sent = ArgumentCaptor.forClass(ExplainRequest.class);
        verify(ml).explain(sent.capture());
        assertThat(sent.getValue().modelId()).isEqualTo("run-123");
        assertThat(sent.getValue().method()).isEqualTo("shap");
        assertThat(sent.getValue().params()).containsEntry("interactions", false);
        assertThat(sent.getValue().rows()).isEqualTo(5);
    }

    @Test
    void mlServiceErrorKeepsItsCodeAndMessage() throws Exception {
        given(ml.explain(any())).willThrow(new ResponseStatusException(
            HttpStatusCode.valueOf(404), "Modèle local-abc introuvable : relancez l'entraînement."));

        mvc.perform(post("/api/explain")
                .with(TestUsers.user())
                .contentType(MediaType.APPLICATION_JSON)
                .content(REQUEST))
            .andExpect(status().is(404))
            .andExpect(status().reason("Modèle local-abc introuvable : relancez l'entraînement."));
    }
}
