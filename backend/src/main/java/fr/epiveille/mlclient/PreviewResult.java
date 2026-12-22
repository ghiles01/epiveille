package fr.epiveille.mlclient;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;
import java.util.List;

/** Aperçu de la version originale et du résultat temporaire de la recette. */
@JsonIgnoreProperties(ignoreUnknown = true)
public record PreviewResult(Table before, Table after) {

    /** Les effectifs concernent le tableau complet, seules les premières lignes sont transmises. */
    @JsonIgnoreProperties(ignoreUnknown = true)
    public record Table(
        long rowCount,
        int columnCount,
        long missingCount,
        List<String> columns,
        List<List<Object>> rows) {
    }
}
