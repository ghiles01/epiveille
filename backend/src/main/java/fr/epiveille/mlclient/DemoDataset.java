package fr.epiveille.mlclient;

/**
 * Un jeu de démonstration de ml-service (route GET /training/datasets).
 *
 * @param ref référence à envoyer dans TrainingRequest.dataset, par exemple "demo:breast_cancer"
 * @param task "classification" ou "regression"
 * @param target colonne à prédire
 * @param rows nombre de lignes
 * @param columns nombre de colonnes explicatives (sans la cible)
 */
public record DemoDataset(
    String ref,
    String label,
    String task,
    String target,
    String description,
    String source,
    int rows,
    int columns) {
}
