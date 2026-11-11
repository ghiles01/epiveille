package fr.epiveille.agent;

import org.springframework.stereotype.Service;

/**
 * L'agent : comprend la question, appelle les outils, rédige la réponse (lot 5).
 *
 * <p>Garde-fous : aucun chiffre qui ne vient pas d'un outil, semaine de données et version
 * du modèle toujours citées, incertitude toujours mentionnée.
 */
@Service
public class AgentService {

    public String answer(String question, String userEmail) {
        throw new UnsupportedOperationException("AgentService : pas encore implémenté (lot 5).");
    }
}
