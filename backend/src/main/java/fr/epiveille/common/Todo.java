package fr.epiveille.common;

import org.springframework.http.HttpStatus;
import org.springframework.web.server.ResponseStatusException;

/**
 * Marque une route du squelette qui n'est pas encore codée : elle répond 501 avec un message.
 *
 * <p>Exemple : {@code throw Todo.notImplemented("Import de fichier", "lot 1");}
 */
public final class Todo {

    private Todo() {
    }

    public static ResponseStatusException notImplemented(String what, String lot) {
        return new ResponseStatusException(
            HttpStatus.NOT_IMPLEMENTED, what + " : pas encore implémenté (" + lot + ").");
    }
}
