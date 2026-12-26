package fr.epiveille.mlclient;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;
import com.fasterxml.jackson.annotation.JsonInclude;
import com.fasterxml.jackson.annotation.JsonSubTypes;
import com.fasterxml.jackson.annotation.JsonTypeInfo;
import java.util.List;
import java.util.Map;

/** Profil d'une version de jeu de données et statistiques par nom de colonne. */
@JsonIgnoreProperties(ignoreUnknown = true)
public record ProfileResult(
    DatasetProfile profile,
    Map<String, ColumnStatistics> statistics,
    List<DatasetWarning> warnings) {

    @JsonIgnoreProperties(ignoreUnknown = true)
    public record DatasetProfile(
        long rowCount, int columnCount, long missingCount, double missingPercentage,
        long duplicateRows, List<ColumnProfile> columns) {
    }

    @JsonIgnoreProperties(ignoreUnknown = true)
    public record ColumnProfile(
        String name, String type, long missingCount, double missingPercentage,
        long uniqueCount, long duplicateCount) {
    }

    /** Le champ type de FastAPI détermine quelles statistiques lire pour chaque colonne. */
    @JsonTypeInfo(use = JsonTypeInfo.Id.NAME, include = JsonTypeInfo.As.EXISTING_PROPERTY,
        property = "type", visible = true)
    @JsonSubTypes({
        @JsonSubTypes.Type(value = NumericStatistics.class, name = "number"),
        @JsonSubTypes.Type(value = CategoricalStatistics.class, names = {"category", "boolean"})
    })
    public sealed interface ColumnStatistics permits NumericStatistics, CategoricalStatistics {
        String type();
        long count();
    }

    @JsonIgnoreProperties(ignoreUnknown = true)
    @JsonInclude(JsonInclude.Include.ALWAYS)
    public record NumericStatistics(
        String type, long count, Double mean, Double median, Double q1, Double q3,
        Double min, Double max, Double std) implements ColumnStatistics {
    }

    @JsonIgnoreProperties(ignoreUnknown = true)
    public record CategoricalStatistics(
        String type, long count, List<String> mode, List<Frequency> frequencies)
        implements ColumnStatistics {
    }

    @JsonIgnoreProperties(ignoreUnknown = true)
    public record Frequency(String value, long count, double percentage) {
    }

    @JsonIgnoreProperties(ignoreUnknown = true)
    @JsonInclude(JsonInclude.Include.NON_NULL)
    public record DatasetWarning(
        String type, String column, String message, Double percentage, String duplicateOf) {
    }
}
