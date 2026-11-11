package fr.epiveille.user;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;

/** Crée les comptes de test au démarrage. Actif seulement si SEED_DEV_USERS=true. */
@Component
@ConditionalOnProperty(name = "app.seed.dev-users", havingValue = "true")
public class DevUserSeeder implements ApplicationRunner {

    private static final Logger log = LoggerFactory.getLogger(DevUserSeeder.class);

    private final UserRepository users;
    private final PasswordEncoder passwordEncoder;
    private final String password;

    public DevUserSeeder(UserRepository users, PasswordEncoder passwordEncoder,
                         @Value("${app.seed.dev-password:}") String password) {
        if (password.isBlank()) {
            throw new IllegalStateException("DEV_USERS_PASSWORD est vide alors que SEED_DEV_USERS=true.");
        }
        this.users = users;
        this.passwordEncoder = passwordEncoder;
        this.password = password;
    }

    @Override
    @Transactional
    public void run(ApplicationArguments args) {
        create("admin@epiveille.local", "Administrateur de test", Role.ADMIN);
        create("expert@epiveille.local", "Expert de test", Role.EXPERT);
        create("user@epiveille.local", "Utilisateur de test", Role.USER);
    }

    private void create(String email, String fullName, Role role) {
        if (users.existsByEmail(email)) {
            return;
        }
        users.save(new User(email, passwordEncoder.encode(password), fullName, role));
        log.info("Compte de test créé : {} ({})", email, role);
    }
}
