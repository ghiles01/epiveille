package fr.epiveille;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;
import org.springframework.boot.test.context.SpringBootTest;

/**
 * Démarre l'application complète : tous les beans, la connexion à PostgreSQL et les
 * migrations Flyway. Détecte une erreur de configuration avant qu'elle n'arrive en Docker.
 *
 * <p>Il faut une base : le test ne tourne que si DB_HOST est défini (sur GitHub, et avec
 * « docker compose run --rm backend-tests »). Les autres tests n'ont pas besoin de base.
 */
@SpringBootTest
@EnabledIfEnvironmentVariable(named = "DB_HOST", matches = ".+")
class EpiVeilleApplicationTests {

    @Test
    void contextLoads() {
    }
}
