package fr.epiveille.query;

import org.springframework.stereotype.Component;

/**
 * Contrôle une requête SQL avant exécution (lot 5).
 *
 * <p>Règles prévues : une seule instruction, SELECT ou WITH uniquement, schéma ml seulement,
 * LIMIT ajouté s'il manque. L'exécution se fait en plus avec le compte en lecture seule
 * (DB_READONLY_USER) : même si ce contrôle laissait passer une erreur, la base refuserait.
 */
@Component
public class SqlGuard {

    /** Lève une exception si la requête n'est pas autorisée. */
    public void check(String sql) {
        throw new UnsupportedOperationException("SqlGuard : pas encore implémenté (lot 5).");
    }
}
