package fr.epiveille.agent.llm;

import java.util.List;

/**
 * Accès au modèle de langage. Deux implémentations prévues (lot 5) : GroqClient (en ligne)
 * et LocalLlmClient (modèle hébergé localement), choisies par la variable LLM_PROVIDER.
 */
public interface LlmClient {

    /** Un message de la conversation : role = "system", "user", "assistant" ou "tool". */
    record Message(String role, String content) {
    }

    /** Envoie la conversation et renvoie la réponse du modèle. */
    String complete(List<Message> messages);
}
