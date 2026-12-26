package fr.epiveille.mlclient;

import com.fasterxml.jackson.annotation.JsonAnySetter;
import java.util.List;
import java.util.Map;

/**
 * Les critères varient selon l'opérateur. Garder les champs tels que reçus pour que
 * Python puisse valider les valeurs, y compris les null explicites et les codes « 01 ».
 */
public record FilterRequest(List<Map<String, Object>> filters) {
    public FilterRequest {
        if (filters == null) {
            throw new IllegalArgumentException("La liste des filtres est obligatoire.");
        }
    }

    @JsonAnySetter
    public void rejectUnknownField(String field, Object value) {
        throw new IllegalArgumentException("Champ de sélection inconnu : " + field);
    }
}
