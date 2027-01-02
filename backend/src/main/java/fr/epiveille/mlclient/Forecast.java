package fr.epiveille.mlclient;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;

/**
 * Une prévision du cycle hebdomadaire (GET /forecasts de ml-service).
 *
 * <p>phase est null tant que la phase de l'épidémie n'est pas calculée par ml-service.
 */
@JsonIgnoreProperties(ignoreUnknown = true)
public record Forecast(
    String regionCode,
    String regionName,
    String originWeek,
    String week,
    int horizonWeeks,
    double value,
    double lower,
    double upper,
    String phase,
    String modelVersion) {
}
