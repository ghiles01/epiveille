package fr.epiveille.mlclient;

import static org.assertj.core.api.Assertions.assertThat;

import java.io.IOException;
import java.lang.reflect.RecordComponent;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Arrays;
import java.util.Map;
import java.util.Set;
import java.util.TreeSet;
import java.util.stream.Collectors;
import java.util.stream.Stream;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.Arguments;
import org.junit.jupiter.params.provider.MethodSource;
import tools.jackson.databind.json.JsonMapper;

/**
 * Les records Java qui lisent les réponses de ml-service ont exactement les champs décrits par
 * le contrat contracts/ml-service.openapi.json.
 *
 * <p>Si ce test échoue, un schéma a changé côté Python : mettez le record à jour (ajout,
 * suppression ou renommage du champ), puis relancez les tests.
 */
class MlServiceContractTest {

    /** Le dossier de travail des tests Maven est backend/ : le contrat est à côté. */
    private static final Path CONTRACT = Path.of("..", "contracts", "ml-service.openapi.json");

    private static Map<?, ?> schemas;

    @BeforeAll
    static void readContract() throws IOException {
        assertThat(CONTRACT).as("contrat de ml-service").exists();
        Map<?, ?> spec = JsonMapper.builder().build().readValue(Files.readString(CONTRACT), Map.class);
        schemas = (Map<?, ?>) ((Map<?, ?>) spec.get("components")).get("schemas");
    }

    /** Chaque record, avec le nom de son schéma dans le contrat (classe Python). */
    static Stream<Arguments> records() {
        return Stream.of(
            Arguments.of(AlgorithmInfo.class, "AlgorithmOut"),
            Arguments.of(AlgorithmInfo.Param.class, "ParamOut"),
            Arguments.of(DatasetSummary.class, "DatasetSummaryOut"),
            Arguments.of(DemoDataset.class, "DemoDatasetOut"),
            Arguments.of(PreviewRequest.class, "PreviewRequest"),
            Arguments.of(PreviewRequest.Recipe.class, "RecipeIn"),
            Arguments.of(PreviewRequest.Step.class, "RecipeStepIn"),
            Arguments.of(PreviewResult.class, "PreviewOut"),
            Arguments.of(PreviewResult.Table.class, "PreviewTableOut"),
            Arguments.of(ProfileResult.class, "ProfileOut"),
            Arguments.of(FilterRequest.class, "FilterRequest"),
            Arguments.of(ProfileResult.DatasetProfile.class, "DatasetProfileOut"),
            Arguments.of(ProfileResult.ColumnProfile.class, "ColumnProfileOut"),
            Arguments.of(ProfileResult.NumericStatistics.class, "NumericStatisticsOut"),
            Arguments.of(ProfileResult.CategoricalStatistics.class, "CategoricalStatisticsOut"),
            Arguments.of(ProfileResult.Frequency.class, "FrequencyOut"),
            Arguments.of(ProfileResult.DatasetWarning.class, "WarningOut"),
            Arguments.of(ChartResult.Histogram.class, "HistogramOut"),
            Arguments.of(ChartResult.Boxplot.class, "BoxplotOut"),
            Arguments.of(ChartResult.Scatter.class, "ScatterOut"),
            Arguments.of(ChartResult.BarChart.class, "BarChartOut"),
            Arguments.of(ChartResult.TimeSeries.class, "TimeSeriesOut"),
            Arguments.of(ChartResult.RegionMap.class, "MapOut"),
            Arguments.of(ChartResult.HistogramBin.class, "HistogramBinOut"),
            Arguments.of(ChartResult.BoxplotData.class, "BoxplotDataOut"),
            Arguments.of(ChartResult.ScatterPoint.class, "ScatterPointOut"),
            Arguments.of(ChartResult.Bar.class, "BarOut"),
            Arguments.of(ChartResult.TimePoint.class, "TimePointOut"),
            Arguments.of(ChartResult.RegionValue.class, "RegionValueOut"),
            Arguments.of(CorrelationMatrix.class, "CorrelationMatrixOut"),
            Arguments.of(TargetCorrelations.class, "TargetCorrelationsOut"),
            Arguments.of(TrainingRequest.class, "TrainingRequest"),
            Arguments.of(TrainingResult.class, "TrainingResult"),
            Arguments.of(TrainingResult.FeatureImportance.class, "FeatureImportanceOut"),
            Arguments.of(ExplainRequest.class, "ExplainRequest"),
            Arguments.of(ExplainResult.class, "ExplainResult"),
            Arguments.of(Forecast.class, "ForecastOut"),
            Arguments.of(ObservedWeek.class, "ObservedWeekOut"));
    }

    @ParameterizedTest(name = "{0} = {1}")
    @MethodSource("records")
    void recordMatchesTheContract(Class<?> record, String schemaName) {
        Map<?, ?> schema = (Map<?, ?>) schemas.get(schemaName);
        assertThat(schema).as("schéma %s dans le contrat", schemaName).isNotNull();

        Set<String> inContract = ((Map<?, ?>) schema.get("properties")).keySet().stream()
            .map(Object::toString)
            .collect(Collectors.toCollection(TreeSet::new));
        Set<String> inJava = Arrays.stream(record.getRecordComponents())
            .map(RecordComponent::getName)
            .collect(Collectors.toCollection(TreeSet::new));

        assertThat(inJava)
            .as("champs de %s comparés au schéma %s de ml-service", record.getSimpleName(), schemaName)
            .isEqualTo(inContract);
    }
}
