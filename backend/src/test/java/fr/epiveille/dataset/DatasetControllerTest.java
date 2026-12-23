package fr.epiveille.dataset;

import static org.mockito.BDDMockito.given;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.springframework.security.test.web.servlet.setup.SecurityMockMvcConfigurers.springSecurity;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.multipart;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import fr.epiveille.config.SecurityConfig;
import fr.epiveille.mlclient.DatasetSummary;
import fr.epiveille.mlclient.MlServiceClient;
import fr.epiveille.support.TestUsers;
import java.nio.charset.StandardCharsets;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.webmvc.test.autoconfigure.WebMvcTest;
import org.springframework.context.annotation.Import;
import org.springframework.http.HttpStatusCode;
import org.springframework.mock.web.MockMultipartFile;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;
import org.springframework.web.context.WebApplicationContext;
import org.springframework.web.server.ResponseStatusException;

/** Vérifie le contrôle d'accès et le relais des imports vers ml-service. */
@WebMvcTest(DatasetController.class)
@Import(SecurityConfig.class)
class DatasetControllerTest {

    @Autowired
    private WebApplicationContext context;

    @MockitoBean
    private MlServiceClient ml;

    private MockMvc mvc;
    private final MockMultipartFile csv = new MockMultipartFile(
        "file", "régions.csv", "text/csv", "région;valeur\n01;12".getBytes(StandardCharsets.UTF_8));

    @BeforeEach
    void setUp() {
        mvc = MockMvcBuilders.webAppContextSetup(context).apply(springSecurity()).build();
    }

    @Test
    void uploadRequiresAuthentication() throws Exception {
        mvc.perform(multipart("/api/datasets").file(csv))
            .andExpect(status().isUnauthorized());
        verifyNoInteractions(ml);
    }

    @Test
    void uploadRequiresFile() throws Exception {
        mvc.perform(multipart("/api/datasets").with(TestUsers.user()))
            .andExpect(status().isBadRequest());
        verifyNoInteractions(ml);
    }

    @Test
    void userCanUploadCsv() throws Exception {
        given(ml.uploadDataset(csv)).willReturn(new DatasetSummary(
            42, "régions.csv", DatasetSummary.Origin.UPLOADED, 1, "Jeu de données importé."));

        mvc.perform(multipart("/api/datasets").file(csv).with(TestUsers.user()))
            .andExpect(status().isCreated())
            .andExpect(jsonPath("$.id").value(42))
            .andExpect(jsonPath("$.name").value("régions.csv"))
            .andExpect(jsonPath("$.origin").value("UPLOADED"))
            .andExpect(jsonPath("$.latestVersion").value(1))
            .andExpect(jsonPath("$.description").value("Jeu de données importé."));
        verify(ml).uploadDataset(csv);
    }

    @Test
    void uploadPreservesValidationMessage() throws Exception {
        given(ml.uploadDataset(csv)).willThrow(new ResponseStatusException(
            HttpStatusCode.valueOf(422), "Colonnes dupliquées."));

        mvc.perform(multipart("/api/datasets").file(csv).with(TestUsers.user()))
            .andExpect(status().is(422))
            .andExpect(jsonPath("$.message").value("Colonnes dupliquées."));
    }

    @Test
    void uploadRejectsUnsupportedFormatWithReadableMessage() throws Exception {
        var file = new MockMultipartFile("file", "README.md", "text/markdown", new byte[0]);
        given(ml.uploadDataset(file)).willThrow(new ResponseStatusException(
            HttpStatusCode.valueOf(422), "Sélectionnez un fichier CSV ou XLSX."));

        mvc.perform(multipart("/api/datasets").file(file).with(TestUsers.user()))
            .andExpect(status().is(422))
            .andExpect(jsonPath("$.message").value("Sélectionnez un fichier CSV ou XLSX."));
    }

    @Test
    void uploadDoesNotExposeInternalErrors() throws Exception {
        given(ml.uploadDataset(csv)).willThrow(new ResponseStatusException(
            HttpStatusCode.valueOf(502), "Détail interne"));

        mvc.perform(multipart("/api/datasets").file(csv).with(TestUsers.user()))
            .andExpect(status().isBadGateway())
            .andExpect(jsonPath("$.message").doesNotExist());
    }
}
