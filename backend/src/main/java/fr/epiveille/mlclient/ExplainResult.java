package fr.epiveille.mlclient;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;
import java.util.List;
import java.util.Map;

/**
 * Explication d'un modèle (réponse de POST /explain dans ml-service).
 *
 * <p>Le contenu de {@code result} dépend de la méthode (SHAP, importance, contrefactuels) :
 * le backend le transmet tel quel à l'interface, sans l'interpréter.
 *
 * @param features colonnes vues par le modèle (après la recette)
 * @param sample lignes expliquées, dans l'ordre
 * @param actual vraie valeur de la cible pour chaque ligne expliquée
 */
@JsonIgnoreProperties(ignoreUnknown = true)
public record ExplainResult(
    String modelId,
    String method,
    String family,
    String algorithm,
    String target,
    Integer rows,
    List<String> features,
    List<Map<String, Object>> sample,
    List<Object> actual,
    Map<String, Object> result) {
}
