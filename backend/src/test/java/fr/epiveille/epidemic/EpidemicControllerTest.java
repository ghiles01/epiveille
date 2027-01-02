package fr.epiveille.epidemic;

import static org.mockito.BDDMockito.given;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.springframework.security.test.web.servlet.setup.SecurityMockMvcConfigurers.springSecurity;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import fr.epiveille.config.SecurityConfig;
import fr.epiveille.mlclient.Forecast;
import fr.epiveille.mlclient.MlServiceClient;
import fr.epiveille.mlclient.ObservedWeek;
import fr.epiveille.support.TestUsers;
import java.util.List;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.webmvc.test.autoconfigure.WebMvcTest;
import org.springframework.context.annotation.Import;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;
import org.springframework.web.context.WebApplicationContext;

/** Le backend relaie les prévisions de ml-service, pour un utilisateur connecté. */
@WebMvcTest(EpidemicController.class)
@Import(SecurityConfig.class)
class EpidemicControllerTest {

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
    void forecastsNeedALoggedInUser() throws Exception {
        mvc.perform(get("/api/forecasts")).andExpect(status().isUnauthorized());
        mvc.perform(get("/api/forecasts/history").param("region", "84"))
            .andExpect(status().isUnauthorized());
        verifyNoInteractions(ml);
    }

    @Test
    void forecastsAreRelayedWithTheirFilters() throws Exception {
        given(ml.forecasts("84", 2)).willReturn(List.of(new Forecast(
            "84", "Auvergne-Rhône-Alpes", "2026-S52", "2027-S01", 2,
            1300.0, 950.0, 1700.0, null, "lightgbm_quantile")));

        mvc.perform(get("/api/forecasts").param("region", "84").param("horizon", "2")
                .with(TestUsers.user()))
            .andExpect(status().isOk())
            .andExpect(jsonPath("$.length()").value(1))
            .andExpect(jsonPath("$[0].week").value("2027-S01"))
            .andExpect(jsonPath("$[0].upper").value(1700.0))
            .andExpect(jsonPath("$[0].phase").isEmpty());
    }

    @Test
    void historyCoversTwentyWeeksByDefault() throws Exception {
        given(ml.forecastHistory("84", 20))
            .willReturn(List.of(new ObservedWeek("84", "2026-S52", 1100.0)));

        mvc.perform(get("/api/forecasts/history").param("region", "84").with(TestUsers.user()))
            .andExpect(status().isOk())
            .andExpect(jsonPath("$[0].week").value("2026-S52"))
            .andExpect(jsonPath("$[0].value").value(1100.0));
        verify(ml).forecastHistory("84", 20);
    }
}
