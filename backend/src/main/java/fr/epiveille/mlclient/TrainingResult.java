package fr.epiveille.mlclient;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;
import java.util.List;
import java.util.Map;

/**
 * Résultat d'un entraînement (réponse de POST /training dans ml-service).
 *
 * @param modelId à donner à POST /explain : le run MLflow, ou « local-… » sans MLflow
 * @param runId identifiant du run dans MLflow, null si MLflow n'a pas répondu
 * @param experiment nom de l'expérience MLflow, par exemple "atelier-classification"
 * @param trackingWarning message à afficher si le run n'a pas été enregistré
 * @param metrics mesures sur la partie test (accuracy, f1, roc_auc… ou mae, rmse, r2)
 * @param labels classes, dans l'ordre des lignes et colonnes de confusionMatrix
 * @param confusionMatrix [classe réelle][classe prédite], vide en régression
 * @param featureImportances colonnes les plus utiles au modèle (vide si le modèle n'en donne pas)
 * @param recipeSteps nombre d'étapes de la recette appliquée (0 sans recette ; null si
 *     ml-service ne l'envoie pas, d'où Integer et pas int)
 */
@JsonIgnoreProperties(ignoreUnknown = true)
public record TrainingResult(
    String modelId,
    String runId,
    String experiment,
    String trackingWarning,
    String family,
    String algorithm,
    String dataset,
    String target,
    int trainRows,
    int testRows,
    Map<String, Double> metrics,
    List<String> labels,
    List<List<Integer>> confusionMatrix,
    List<FeatureImportance> featureImportances,
    double durationSeconds,
    Integer recipeSteps) {

    @JsonIgnoreProperties(ignoreUnknown = true)
    public record FeatureImportance(String feature, double importance) {
    }
}
