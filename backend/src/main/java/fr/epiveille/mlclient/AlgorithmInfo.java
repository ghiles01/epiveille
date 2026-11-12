package fr.epiveille.mlclient;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;
import java.util.List;

/** Un algorithme du registre de ml-service (route GET /algorithms). */
@JsonIgnoreProperties(ignoreUnknown = true)
public record AlgorithmInfo(
    String family,
    String key,
    String label,
    String description,
    List<Param> params,
    boolean implemented) {

    /** Un réglage, affiché comme un champ de formulaire dans l'interface. */
    @JsonIgnoreProperties(ignoreUnknown = true)
    public record Param(
        String name,
        String type,
        Object defaultValue,
        String label,
        Double min,
        Double max,
        List<String> choices,
        String help) {
    }
}
