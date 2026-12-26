package fr.epiveille.mlclient;

import com.fasterxml.jackson.annotation.JsonInclude;
import java.util.Map;

/**
 * Demande d'entraînement, envoyée par l'interface puis transmise à ml-service (POST /training).
 *
 * <p>Les champs vides ne sont pas envoyés : ml-service applique alors ses valeurs par défaut.
 *
 * @param family "classification" ou "regression"
 * @param algorithm clé du registre, par exemple "random_forest"
 * @param dataset référence du jeu, par exemple "demo:breast_cancer"
 * @param target colonne à prédire
 * @param params réglages de l'algorithme (nom → valeur)
 * @param testSize part des lignes gardées pour le test, entre 0,1 et 0,5
 * @param recipe recette de prétraitement (T6), apprise sur l'entraînement seul ; null = aucune
 * @param requestedBy utilisateur connecté, rempli par le backend
 */
@JsonInclude(JsonInclude.Include.NON_NULL)
public record TrainingRequest(
    String family,
    String algorithm,
    String dataset,
    String target,
    Map<String, Object> params,
    Double testSize,
    PreviewRequest.Recipe recipe,
    String requestedBy) {

    /** La même demande, attribuée à un utilisateur (ce que l'interface envoie est ignoré). */
    public TrainingRequest withRequestedBy(String user) {
        return new TrainingRequest(family, algorithm, dataset, target, params, testSize, recipe, user);
    }
}
