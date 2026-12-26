package fr.epiveille.preprocessing;

import static org.hamcrest.Matchers.containsString;
import static org.hamcrest.Matchers.nullValue;
import static org.mockito.BDDMockito.given;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.springframework.security.test.web.servlet.setup.SecurityMockMvcConfigurers.springSecurity;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import fr.epiveille.config.SecurityConfig;
import fr.epiveille.mlclient.AlgorithmInfo;
import fr.epiveille.mlclient.MlServiceClient;
import fr.epiveille.mlclient.PreviewRequest;
import fr.epiveille.mlclient.PreviewResult;
import fr.epiveille.support.TestUsers;
import java.util.Arrays;
import java.util.Collections;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;
import org.junit.jupiter.params.provider.ValueSource;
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

/** Accès aux étapes du registre et à la simulation d'une recette depuis l'atelier. */
@WebMvcTest(PreprocessingController.class)
@Import(SecurityConfig.class)
class PreprocessingControllerTest {

    private static final String PREVIEW = "/api/preprocessing/preview";
    private static final String STEPS = "/api/preprocessing/steps";
    private static final String BODY = """
        {"datasetId":1509002834705529,"version":2,"rows":1,"recipe":{"steps":[
          {"key":"impute","params":{"columns":"taux"}},
          {"key":"scale","params":{"columns":"taux","method":"minmax"}}
        ]}}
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
    void bothRoutesRequireAuthentication() throws Exception {
        mvc.perform(get(STEPS)).andExpect(status().isUnauthorized());
        mvc.perform(post(PREVIEW).contentType(MediaType.APPLICATION_JSON).content(BODY))
            .andExpect(status().isUnauthorized());
        verifyNoInteractions(ml);
    }

    @Test
    void stepsComeFromPreprocessingRegistry() throws Exception {
        var step = new AlgorithmInfo("preprocessing", "impute", "Remplir", "", List.of(), true);
        given(ml.algorithms("preprocessing")).willReturn(List.of(step));
        mvc.perform(get(STEPS).with(TestUsers.user()))
            .andExpect(status().isOk())
            .andExpect(jsonPath("$[0].key").value("impute"));
    }

    @Test
    void previewKeepsVersionOrderAndCellTypes() throws Exception {
        var steps = List.of(
            new PreviewRequest.Step("impute", Map.of("columns", "taux")),
            new PreviewRequest.Step("scale", Map.of("columns", "taux", "method", "minmax")));
        var request = new PreviewRequest(1509002834705529L, 2, new PreviewRequest.Recipe(steps), 1);
        var columns = List.of("region", "taux", "actif");
        var before = new PreviewResult.Table(13, 3, 1, columns, List.of(Arrays.asList("01", null, true)));
        var after = new PreviewResult.Table(13, 3, 0, columns, List.of(List.of("01", 0.5, true)));
        given(ml.preview(request)).willReturn(new PreviewResult(before, after));

        mvc.perform(post(PREVIEW).with(TestUsers.user()).contentType(MediaType.APPLICATION_JSON).content(BODY))
            .andExpect(status().isOk())
            .andExpect(jsonPath("$.before.rowCount").value(13))
            .andExpect(jsonPath("$.before.rows[0][1]").value(nullValue()))
            .andExpect(jsonPath("$.after.missingCount").value(0))
            .andExpect(jsonPath("$.after.rows[0][0]").value("01"))
            .andExpect(jsonPath("$.after.rows[0][1]").value(0.5))
            .andExpect(jsonPath("$.after.rows[0][2]").value(true));
    }

    @ParameterizedTest
    @ValueSource(strings = {"null", "3.5", "\"3\""})
    void explicitNullAndNonIntegerRowLimitsAreRejected(String rows) throws Exception {
        mvc.perform(post(PREVIEW).with(TestUsers.user()).contentType(MediaType.APPLICATION_JSON)
                .content("""
                    {"datasetId":12,"version":1,"recipe":{"steps":[]},"rows":%s}
                    """.formatted(rows)))
            .andExpect(status().is(422))
            .andExpect(jsonPath("$.message").value(containsString("rows")));
        verifyNoInteractions(ml);
    }

    @ParameterizedTest
    @ValueSource(strings = {"null", "[]"})
    void explicitNullAndNonObjectParamsAreRejectedEvenAfterAValidStep(String params) throws Exception {
        mvc.perform(post(PREVIEW).with(TestUsers.user()).contentType(MediaType.APPLICATION_JSON)
                .content("""
                    {"datasetId":12,"version":1,"rows":3,"recipe":{"steps":[
                      {"key":"impute","params":{}},{"key":"scale","params":%s}
                    ]}}
                    """.formatted(params)))
            .andExpect(status().is(422))
            .andExpect(jsonPath("$.message").value(containsString("params")));
        verifyNoInteractions(ml);
    }

    @Test
    void omittedFieldsEmptyParamsAndNullIndividualSettingsAreAllowed() throws Exception {
        var steps = List.of(
            new PreviewRequest.Step("impute", null),
            new PreviewRequest.Step("scale", Map.of()),
            new PreviewRequest.Step("one_hot", Collections.singletonMap("columns", null)));
        var request = new PreviewRequest(12L, 1, new PreviewRequest.Recipe(steps), null);
        var table = new PreviewResult.Table(1, 1, 0, List.of("x"), List.of(List.of(1)));
        given(ml.preview(request)).willReturn(new PreviewResult(table, table));
        mvc.perform(post(PREVIEW).with(TestUsers.user()).contentType(MediaType.APPLICATION_JSON)
                .content("""
                    {"datasetId":12,"version":1,"recipe":{"steps":[
                      {"key":"impute"},{"key":"scale","params":{}},{"key":"one_hot","params":{"columns":null}}
                    ]}}
                    """))
            .andExpect(status().isOk())
            .andExpect(jsonPath("$.after.rowCount").value(1));
    }

    @Test
    void invalidRecipeShapeReturnsValidationError() throws Exception {
        mvc.perform(post(PREVIEW).with(TestUsers.user()).contentType(MediaType.APPLICATION_JSON)
                .content("""
                    {"datasetId":12,"version":1,"recipe":{"steps":"impute"}}
                    """))
            .andExpect(status().is(422))
            .andExpect(jsonPath("$.message").isNotEmpty());
        verifyNoInteractions(ml);
    }

    @Test
    void malformedJsonStillReturnsBadRequest() throws Exception {
        mvc.perform(post(PREVIEW).with(TestUsers.user()).contentType(MediaType.APPLICATION_JSON)
                .content("{"))
            .andExpect(status().isBadRequest());
        verifyNoInteractions(ml);
    }

    @ParameterizedTest
    @CsvSource({"404,Version introuvable.", "422,Recette invalide."})
    void previewErrorsKeepTheirMessage(int code, String message) throws Exception {
        var request = new PreviewRequest(12L, 1, new PreviewRequest.Recipe(List.of()), null);
        given(ml.preview(request)).willThrow(new ResponseStatusException(HttpStatusCode.valueOf(code), message));
        mvc.perform(post(PREVIEW).with(TestUsers.user()).contentType(MediaType.APPLICATION_JSON)
                .content("""
                    {"datasetId":12,"version":1,"recipe":{"steps":[]}}
                    """))
            .andExpect(status().is(code))
            .andExpect(jsonPath("$.message").value(message));
    }
}
