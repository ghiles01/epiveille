package fr.epiveille.mlclient;

import com.fasterxml.jackson.annotation.JsonInclude;
import java.util.Map;

/**
 * Demande d'explication d'un modèle entraîné dans l'atelier (POST /explain dans ml-service).
 *
 * @param modelId identifiant renvoyé par l'entraînement (TrainingResult.modelId)
 * @param method clé du registre « explain » : "shap", "importance" ou "dice"
 * @param params réglages de la méthode (nom → valeur)
 * @param rows nombre de lignes de la partie test à expliquer (1 à 500) ; null = 50
 */
@JsonInclude(JsonInclude.Include.NON_NULL)
public record ExplainRequest(String modelId, String method, Map<String, Object> params, Integer rows) {
}
