package fr.epiveille.mlclient;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;

/** La valeur observée d'une semaine (GET /forecasts/history de ml-service). */
@JsonIgnoreProperties(ignoreUnknown = true)
public record ObservedWeek(String regionCode, String week, double value) {
}
