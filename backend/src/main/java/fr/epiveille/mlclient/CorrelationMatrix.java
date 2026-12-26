package fr.epiveille.mlclient;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;
import java.util.List;

/** Les coefficients indéfinis restent nuls et chaque paire conserve son effectif. */
@JsonIgnoreProperties(ignoreUnknown = true)
public record CorrelationMatrix(
    String method, List<String> columns, List<List<Double>> matrix, List<List<Long>> counts) {
}
