package fr.epiveille.support;

import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.jwt;

import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.test.web.servlet.request.RequestPostProcessor;

/**
 * Faux utilisateurs connectés pour les tests des routes.
 *
 * <p>Exemple : {@code mvc.perform(get("/api/alerts").with(TestUsers.expert()))}
 */
public final class TestUsers {

    private TestUsers() {
    }

    public static RequestPostProcessor user() {
        return as("user@epiveille.local", "USER");
    }

    public static RequestPostProcessor expert() {
        return as("expert@epiveille.local", "EXPERT");
    }

    public static RequestPostProcessor admin() {
        return as("admin@epiveille.local", "ADMIN");
    }

    /** Un jeton JWT déjà vérifié, avec l'e-mail en sujet et le rôle, comme JwtService. */
    public static RequestPostProcessor as(String email, String role) {
        return jwt()
            .jwt(token -> token.subject(email).claim("role", role))
            .authorities(new SimpleGrantedAuthority("ROLE_" + role));
    }
}
