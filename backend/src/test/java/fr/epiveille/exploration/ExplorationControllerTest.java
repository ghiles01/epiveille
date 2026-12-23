package fr.epiveille.exploration;

import static org.hamcrest.Matchers.nullValue;
import static org.mockito.BDDMockito.given;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.springframework.security.test.web.servlet.setup.SecurityMockMvcConfigurers.springSecurity;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import fr.epiveille.config.SecurityConfig;
import fr.epiveille.mlclient.ChartResult;
import fr.epiveille.mlclient.CorrelationMatrix;
import fr.epiveille.mlclient.FilterRequest;
import fr.epiveille.mlclient.MlServiceClient;
import fr.epiveille.mlclient.ProfileResult;
import fr.epiveille.mlclient.TargetCorrelations;
import fr.epiveille.support.TestUsers;
import java.util.Arrays;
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

/** Accès au profil depuis l'atelier, avec la sécurité du backend. */
@WebMvcTest(ExplorationController.class)
@Import(SecurityConfig.class)
class ExplorationControllerTest {

    private static final String URL = "/api/datasets/12/profile";
    private static final String BODY = """
        {"filters":[{"column":"region","operator":"equals","value":"01"}]}
        """;
    private static final FilterRequest FILTERS = new FilterRequest(List.of(
        Map.of("column", "region", "operator", "equals", "value", "01")));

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
    void profileRequiresAuthentication() throws Exception {
        mvc.perform(get(URL)).andExpect(status().isUnauthorized());
        verifyNoInteractions(ml);
    }

    @ParameterizedTest
    @ValueSource(strings = {"profile", "charts", "correlations", "correlations/target"})
    void filteredExplorationRequiresAuthentication(String path) throws Exception {
        mvc.perform(post("/api/datasets/12/" + path).contentType(MediaType.APPLICATION_JSON).content(BODY))
            .andExpect(status().isUnauthorized());
        verifyNoInteractions(ml);
    }

    @Test
    void forwardsFiltersAndQueryParameters() throws Exception {
        mvc.perform(post(URL).with(TestUsers.user()).contentType(MediaType.APPLICATION_JSON).content(BODY))
            .andExpect(status().isOk());
        verify(ml).filteredProfile(12, 1, FILTERS);
        mvc.perform(post("/api/datasets/12/charts").with(TestUsers.user())
                .param("version", "2").param("kind", "histogram").param("x", "âge")
                .contentType(MediaType.APPLICATION_JSON).content(BODY))
            .andExpect(status().isOk());
        verify(ml).filteredChart(12, 2, "histogram", "âge", null, FILTERS);
        mvc.perform(post("/api/datasets/12/correlations").with(TestUsers.user())
                .contentType(MediaType.APPLICATION_JSON).content(BODY))
            .andExpect(status().isOk());
        verify(ml).filteredCorrelations(12, 1, "pearson", FILTERS);
        mvc.perform(post("/api/datasets/12/correlations/target").with(TestUsers.user())
                .param("target", "âge").contentType(MediaType.APPLICATION_JSON).content(BODY))
            .andExpect(status().isOk());
        verify(ml).filteredTarget(12, 1, "âge", FILTERS);
    }

    @ParameterizedTest
    @ValueSource(strings = {"{}", "{\"filters\":42}", "{\"filters\":null}", "{\"filters\":[],\"extra\":1}"})
    void rejectsMalformedFilterBody(String body) throws Exception {
        mvc.perform(post(URL).with(TestUsers.user()).contentType(MediaType.APPLICATION_JSON)
                .content(body))
            .andExpect(status().is(422)).andExpect(jsonPath("$.message").isNotEmpty());
        verifyNoInteractions(ml);
    }

    @ParameterizedTest
    @ValueSource(ints = {404, 422})
    void relaysFilterErrors(int statusCode) throws Exception {
        given(ml.filteredProfile(12, 1, FILTERS))
            .willThrow(new ResponseStatusException(HttpStatusCode.valueOf(statusCode), "Sélection invalide."));
        mvc.perform(post(URL).with(TestUsers.user()).contentType(MediaType.APPLICATION_JSON).content(BODY))
            .andExpect(status().is(statusCode)).andExpect(jsonPath("$.message").value("Sélection invalide."));
    }

    @ParameterizedTest
    @ValueSource(strings = {"charts", "correlations", "correlations/target"})
    void explorationRequiresAuthentication(String path) throws Exception {
        mvc.perform(get("/api/datasets/12/" + path)).andExpect(status().isUnauthorized());
        verifyNoInteractions(ml);
    }

    @Test
    void histogramKeepsNullAxis() throws Exception {
        var bin = new ChartResult.HistogramBin(0, 10, 5);
        given(ml.chart(12, 1, "histogram", "âge", null))
            .willReturn(new ChartResult.Histogram("histogram", "âge", null, List.of(bin)));
        mvc.perform(get("/api/datasets/12/charts").with(TestUsers.user())
                .param("kind", "histogram").param("x", "âge"))
            .andExpect(status().isOk())
            .andExpect(jsonPath("$.kind").value("histogram"))
            .andExpect(jsonPath("$.y").hasJsonPath())
            .andExpect(jsonPath("$.y").value(nullValue()))
            .andExpect(jsonPath("$.data[0].count").value(5));
    }

    @Test
    void mapPreservesRegionCodesAndSelectedVersion() throws Exception {
        var point = new ChartResult.RegionValue("01", 42);
        given(ml.chart(12, 2, "map", "region", "taux"))
            .willReturn(new ChartResult.RegionMap("map", "region", "taux", List.of(point)));
        mvc.perform(get("/api/datasets/12/charts").with(TestUsers.user()).param("version", "2")
                .param("kind", "map").param("x", "region").param("y", "taux"))
            .andExpect(status().isOk())
            .andExpect(jsonPath("$.data[0].regionCode").value("01"));
    }

    @Test
    void matrixDefaultsToPearsonAndPreservesUndefinedValues() throws Exception {
        given(ml.correlations(12, 1, "pearson")).willReturn(new CorrelationMatrix(
            "pearson", List.of("a", "b"), List.of(Arrays.asList(1., null), Arrays.asList(null, 1.)),
            List.of(List.of(3L, 1L), List.of(1L, 3L))));
        mvc.perform(get("/api/datasets/12/correlations").with(TestUsers.user()))
            .andExpect(status().isOk())
            .andExpect(jsonPath("$.method").value("pearson"))
            .andExpect(jsonPath("$.matrix[0][1]").value(nullValue()))
            .andExpect(jsonPath("$.counts[0][1]").value(1));
    }

    @Test
    void targetPreservesColumnNames() throws Exception {
        given(ml.targetCorrelations(12, 2, "taux brut"))
            .willReturn(new TargetCorrelations("taux brut", "pearson", Map.of("taux_sos", 0.821)));
        mvc.perform(get("/api/datasets/12/correlations/target").with(TestUsers.user())
                .param("version", "2").param("target", "taux brut"))
            .andExpect(status().isOk())
            .andExpect(jsonPath("$.target").value("taux brut"))
            .andExpect(jsonPath("$.correlations.taux_sos").value(0.821));
    }

    @ParameterizedTest
    @ValueSource(strings = {"charts?kind=bar", "charts?x=age", "correlations/target"})
    void missingParametersAreRejectedBeforeCalculation(String path) throws Exception {
        mvc.perform(get("/api/datasets/12/" + path).with(TestUsers.user()))
            .andExpect(status().isBadRequest());
        verifyNoInteractions(ml);
    }

    @ParameterizedTest
    @CsvSource({"404,Version introuvable.", "422,Deux colonnes numériques requises."})
    void matrixErrorsKeepTheirMessage(int code, String message) throws Exception {
        given(ml.correlations(12, 3, "spearman"))
            .willThrow(new ResponseStatusException(HttpStatusCode.valueOf(code), message));
        mvc.perform(get("/api/datasets/12/correlations").with(TestUsers.user())
                .param("version", "3").param("method", "spearman"))
            .andExpect(status().is(code))
            .andExpect(jsonPath("$.message").value(message));
    }

    @Test
    void defaultVersionPreservesNullAndOptionalFields() throws Exception {
        var column = new ProfileResult.ColumnProfile("age", "number", 1, 50, 1, 0);
        var profile = new ProfileResult.DatasetProfile(2, 1, 1, 50, 0, List.of(column));
        var age = new ProfileResult.NumericStatistics("number", 1, 5., 5., 5., 5., 5., 5., null);
        var warning = new ProfileResult.DatasetWarning("highMissing", "age", "50 % de manquants.", 50., null);
        given(ml.profile(12, 1)).willReturn(new ProfileResult(profile, Map.of("age", age), List.of(warning)));

        mvc.perform(get(URL).with(TestUsers.user()))
            .andExpect(status().isOk())
            .andExpect(jsonPath("$.profile.rowCount").value(2))
            .andExpect(jsonPath("$.profile.columns[0].missingCount").value(1))
            .andExpect(jsonPath("$.statistics.age.type").value("number"))
            .andExpect(jsonPath("$.statistics.age.std").value(nullValue()))
            .andExpect(jsonPath("$.warnings[0].percentage").value(50.0))
            .andExpect(jsonPath("$.warnings[0].duplicateOf").doesNotHaveJsonPath());
        verify(ml).profile(12, 1);
    }

    @Test
    void selectedVersionIsForwarded() throws Exception {
        var column = new ProfileResult.ColumnProfile("actif", "boolean", 0, 0, 1, 0);
        var profile = new ProfileResult.DatasetProfile(1, 1, 0, 0, 0, List.of(column));
        var frequency = new ProfileResult.Frequency("True", 1, 100);
        var stats = new ProfileResult.CategoricalStatistics("boolean", 1, List.of("True"), List.of(frequency));
        given(ml.profile(12, 2)).willReturn(new ProfileResult(profile, Map.of("actif", stats), List.of()));

        mvc.perform(get(URL).param("version", "2").with(TestUsers.user()))
            .andExpect(status().isOk())
            .andExpect(jsonPath("$.statistics.actif.type").value("boolean"))
            .andExpect(jsonPath("$.statistics.actif.frequencies[0].count").value(1));
        verify(ml).profile(12, 2);
    }

    @ParameterizedTest
    @CsvSource({"3,404,Version introuvable.", "0,422,Version invalide."})
    void selectionErrorsKeepTheirMessage(int version, int code, String message) throws Exception {
        given(ml.profile(12, version)).willThrow(new ResponseStatusException(HttpStatusCode.valueOf(code), message));
        mvc.perform(get(URL).param("version", String.valueOf(version)).with(TestUsers.user()))
            .andExpect(status().is(code))
            .andExpect(jsonPath("$.message").value(message));
    }
}
