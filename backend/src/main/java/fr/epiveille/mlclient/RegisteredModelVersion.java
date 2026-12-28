package fr.epiveille.mlclient;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;
import java.util.Map;

/** Détails d'une version MLflow renvoyée après une promotion. */
@JsonIgnoreProperties(ignoreUnknown = true)
public record RegisteredModelVersion(
    String name,
    int version,
    String runId,
    String source,
    String status,
    Map<String, String> aliases,
    Map<String, Double> metrics,
    Map<String, String> tags) {
}
