package fr.epiveille.query;

import org.springframework.stereotype.Service;

/**
 * Traduit une question en SQL avec le modèle de langage (lot 5).
 *
 * <p>Seule la description des tables est envoyée au modèle, jamais les données.
 */
@Service
public class Text2SqlService {

    public String translate(String question) {
        throw new UnsupportedOperationException("Text2SqlService : pas encore implémenté (lot 5).");
    }
}
