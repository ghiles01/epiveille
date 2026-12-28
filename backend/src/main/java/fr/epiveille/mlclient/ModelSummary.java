package fr.epiveille.mlclient;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;

/** Une entrée du registre MLflow, avec ses alias et métriques principales. */
@JsonIgnoreProperties(ignoreUnknown = true)
public record ModelSummary(
    String name,
    String kind,
    Integer championVersion,
    Integer challengerVersion,
    String metric,
    Double championScore,
    Double challengerScore) {
}
