package fr.epiveille.user;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.BDDMockito.given;
import static org.springframework.security.test.web.servlet.setup.SecurityMockMvcConfigurers.springSecurity;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import fr.epiveille.config.SecurityConfig;
import fr.epiveille.support.TestUsers;
import java.util.List;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.webmvc.test.autoconfigure.WebMvcTest;
import org.springframework.context.annotation.Import;
import org.springframework.data.domain.Sort;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;
import org.springframework.web.context.WebApplicationContext;

/** Les routes /api/admin/** sont réservées au rôle ADMIN (règle de SecurityConfig). */
@WebMvcTest(UserAdminController.class)
@Import(SecurityConfig.class)
class AdminAccessTest {

    @Autowired
    private WebApplicationContext context;

    @MockitoBean
    private UserRepository users;

    private MockMvc mvc;

    @BeforeEach
    void setUp() {
        mvc = MockMvcBuilders.webAppContextSetup(context).apply(springSecurity()).build();
        given(users.findAll(any(Sort.class))).willReturn(List.of(
            new User("admin@epiveille.local", "{noop}x", "Administrateur", Role.ADMIN)));
    }

    @Test
    void anonymousIsAskedToLogIn() throws Exception {
        mvc.perform(get("/api/admin/users")).andExpect(status().isUnauthorized());
    }

    @Test
    void userIsForbidden() throws Exception {
        mvc.perform(get("/api/admin/users").with(TestUsers.user())).andExpect(status().isForbidden());
    }

    @Test
    void expertIsForbidden() throws Exception {
        mvc.perform(get("/api/admin/users").with(TestUsers.expert())).andExpect(status().isForbidden());
    }

    @Test
    void adminSeesTheAccounts() throws Exception {
        mvc.perform(get("/api/admin/users").with(TestUsers.admin()))
            .andExpect(status().isOk())
            .andExpect(jsonPath("$[0].email").value("admin@epiveille.local"))
            // L'empreinte du mot de passe ne sort jamais du backend.
            .andExpect(jsonPath("$[0].passwordHash").doesNotExist());
    }
}
