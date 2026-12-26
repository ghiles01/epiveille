package fr.epiveille.training;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.BDDMockito.given;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.springframework.security.test.web.servlet.setup.SecurityMockMvcConfigurers.springSecurity;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import fr.epiveille.config.SecurityConfig;
import fr.epiveille.mlclient.DemoDataset;
import fr.epiveille.mlclient.MlServiceClient;
import fr.epiveille.mlclient.TrainingRequest;
import fr.epiveille.mlclient.TrainingResult;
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

/** Le backend transmet la demande à ml-service, avec l'identité de l'utilisateur connecté. */
@WebMvcTest(TrainingController.class)
@Import(SecurityConfig.class)
class TrainingControllerTest {

    private static final String REQUEST = """
        {
          "family": "classification",
          "algorithm": "random_forest",
          "dataset": "demo:breast_cancer",
          "target": "diagnostic",
          "params": {"n_estimators": 50, "max_depth": null},
          "testSize": 0.25,
          "requestedBy": "quelqu-un-d-autre@exemple.fr"
        }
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
    void trainingNeedsALoggedInUser() throws Exception {
        mvc.perform(post("/api/training").contentType(MediaType.APPLICATION_JSON).content(REQUEST))
            .andExpect(status().isUnauthorized());
        verifyNoInteractions(ml);
    }

    @Test
    void requestIsForwardedWithTheConnectedUser() throws Exception {
        given(ml.train(any())).willReturn(sampleResult());

        mvc.perform(post("/api/training")
                .with(TestUsers.expert())
                .contentType(MediaType.APPLICATION_JSON)
                .content(REQUEST))
            .andExpect(status().isOk())
            .andExpect(jsonPath("$.runId").value("run-123"))
            .andExpect(jsonPath("$.metrics.accuracy").value(0.96))
            .andExpect(jsonPath("$.confusionMatrix[1][1]").value(47));

        ArgumentCaptor<TrainingRequest> sent = ArgumentCaptor.forClass(TrainingRequest.class);
        verify(ml).train(sent.capture());
        // Ce que l'interface envoie dans requestedBy est remplacé par l'utilisateur du jeton.
        assertThat(sent.getValue().requestedBy()).isEqualTo("expert@epiveille.local");
        assertThat(sent.getValue().algorithm()).isEqualTo("random_forest");
        assertThat(((Number) sent.getValue().params().get("n_estimators")).intValue()).isEqualTo(50);
        assertThat(sent.getValue().params()).containsEntry("max_depth", null);
    }

    @Test
    void mlServiceErrorKeepsItsCodeAndMessage() throws Exception {
        given(ml.train(any())).willThrow(new ResponseStatusException(
            HttpStatusCode.valueOf(422), "« Nombre d'arbres » doit être au moins 10."));

        mvc.perform(post("/api/training")
                .with(TestUsers.user())
                .contentType(MediaType.APPLICATION_JSON)
                .content(REQUEST))
            .andExpect(status().is(422))
            .andExpect(status().reason("« Nombre d'arbres » doit être au moins 10."));
    }

    @Test
    void demoDatasetsAreListed() throws Exception {
        given(ml.trainingDatasets()).willReturn(List.of(new DemoDataset(
            "demo:breast_cancer", "Tumeurs du sein", "classification", "diagnostic",
            "569 biopsies", "UCI", 569, 30)));

        mvc.perform(get("/api/training/datasets").with(TestUsers.user()))
            .andExpect(status().isOk())
            .andExpect(jsonPath("$[0].ref").value("demo:breast_cancer"))
            .andExpect(jsonPath("$[0].rows").value(569));
    }

    private static TrainingResult sampleResult() {
        return new TrainingResult(
            "run-123", "run-123", "atelier-classification", null,
            "classification", "random_forest", "demo:breast_cancer", "diagnostic",
            426, 143,
            Map.of("accuracy", 0.96),
            List.of("bénigne", "maligne"),
            List.of(List.of(90, 0), List.of(6, 47)),
            List.of(new TrainingResult.FeatureImportance("worst perimeter", 0.15)),
            1.5, 0);
    }
}
