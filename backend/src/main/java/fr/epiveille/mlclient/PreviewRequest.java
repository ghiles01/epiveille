package fr.epiveille.mlclient;

import com.fasterxml.jackson.annotation.JsonInclude;
import java.util.List;
import java.util.Map;

/** Une recette à simuler sur une version précise, sans enregistrer le résultat. */
public record PreviewRequest(
    Long datasetId,
    Integer version,
    Recipe recipe,
    @JsonInclude(JsonInclude.Include.NON_NULL) Integer rows) {

    /** L'ordre des étapes est celui choisi dans l'atelier. */
    public record Recipe(List<Step> steps) {
    }

    /** Les paramètres dépendent de la clé de l'étape dans le registre. */
    public record Step(String key, @JsonInclude(JsonInclude.Include.NON_NULL) Map<String, Object> params) {
    }
}
