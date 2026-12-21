package fr.epiveille.mlclient;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;
import com.fasterxml.jackson.annotation.JsonInclude;
import com.fasterxml.jackson.annotation.JsonSubTypes;
import com.fasterxml.jackson.annotation.JsonTypeInfo;
import java.util.List;

/** Le champ kind identifie la forme des données à tracer dans l'atelier. */
@JsonTypeInfo(use = JsonTypeInfo.Id.NAME, include = JsonTypeInfo.As.EXISTING_PROPERTY,
    property = "kind", visible = true)
@JsonSubTypes({
    @JsonSubTypes.Type(value = ChartResult.Histogram.class, name = "histogram"),
    @JsonSubTypes.Type(value = ChartResult.Boxplot.class, name = "boxplot"),
    @JsonSubTypes.Type(value = ChartResult.Scatter.class, name = "scatter"),
    @JsonSubTypes.Type(value = ChartResult.BarChart.class, name = "bar"),
    @JsonSubTypes.Type(value = ChartResult.TimeSeries.class, name = "timeseries"),
    @JsonSubTypes.Type(value = ChartResult.RegionMap.class, name = "map")
})
@JsonInclude(JsonInclude.Include.ALWAYS)
public sealed interface ChartResult {
    String kind();
    String x();
    String y();

    @JsonIgnoreProperties(ignoreUnknown = true)
    record Histogram(String kind, String x, String y, List<HistogramBin> data)
        implements ChartResult {
    }

    @JsonIgnoreProperties(ignoreUnknown = true)
    record Boxplot(String kind, String x, String y, BoxplotData data)
        implements ChartResult {
    }

    @JsonIgnoreProperties(ignoreUnknown = true)
    record Scatter(String kind, String x, String y, List<ScatterPoint> data)
        implements ChartResult {
    }

    @JsonIgnoreProperties(ignoreUnknown = true)
    record BarChart(String kind, String x, String y, List<Bar> data)
        implements ChartResult {
    }

    @JsonIgnoreProperties(ignoreUnknown = true)
    record TimeSeries(String kind, String x, String y, List<TimePoint> data)
        implements ChartResult {
    }

    @JsonIgnoreProperties(ignoreUnknown = true)
    record RegionMap(String kind, String x, String y, List<RegionValue> data)
        implements ChartResult {
    }

    @JsonIgnoreProperties(ignoreUnknown = true)
    record HistogramBin(double lower, double upper, long count) {
    }

    @JsonIgnoreProperties(ignoreUnknown = true)
    record BoxplotData(double q1, double median, double q3, double iqr,
        double lowerWhisker, double upperWhisker, List<Double> outliers) {
    }

    @JsonIgnoreProperties(ignoreUnknown = true)
    record ScatterPoint(double x, double y) {
    }

    @JsonIgnoreProperties(ignoreUnknown = true)
    record Bar(String label, long count, double percentage) {
    }

    @JsonIgnoreProperties(ignoreUnknown = true)
    record TimePoint(String x, double y) {
    }

    @JsonIgnoreProperties(ignoreUnknown = true)
    record RegionValue(String regionCode, double value) {
    }
}
