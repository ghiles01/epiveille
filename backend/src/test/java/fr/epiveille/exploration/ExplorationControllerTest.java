package fr.epiveille.exploration;

import static org.hamcrest.Matchers.nullValue;
import static org.mockito.BDDMockito.given;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.springframework.security.test.web.servlet.setup.SecurityMockMvcConfigurers.springSecurity;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import fr.epiveille.config.SecurityConfig;
import fr.epiveille.mlclient.MlServiceClient;
import fr.epiveille.mlclient.ProfileResult;
import fr.epiveille.support.TestUsers;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.webmvc.test.autoconfigure.WebMvcTest;
import org.springframework.context.annotation.Import;
import org.springframework.http.HttpStatusCode;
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
