package fr.epiveille.mlclient;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;

/** Résumé d'un jeu de données renvoyé par ml-service après un import. */
@JsonIgnoreProperties(ignoreUnknown = true)
public record DatasetSummary(long id, String name, Origin origin, int latestVersion, String description) {
    public enum Origin { COLLECTED, UPLOADED }
}
