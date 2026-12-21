package fr.epiveille.mlclient;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;
import java.util.Map;

/** Coefficients définis pour les autres colonnes numériques du jeu de données. */
@JsonIgnoreProperties(ignoreUnknown = true)
public record TargetCorrelations(String target, String method, Map<String, Double> correlations) {
}
