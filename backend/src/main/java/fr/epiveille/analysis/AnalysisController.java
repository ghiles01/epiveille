package fr.epiveille.analysis;

import fr.epiveille.common.Todo;
import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import java.util.List;
import java.util.Map;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.server.ResponseStatusException;

/** Analyses de l'atelier : lancement, suivi, résultats (lots 2 et 4). Données fictives. */
@RestController
@RequestMapping("/api/analyses")
public class AnalysisController {

    public record AnalysisSummary(
        long id, AnalysisType type, String algorithm, long datasetId, AnalysisStatus status, String createdBy) {
    }

    public record AnalysisRequest(
        @NotNull AnalysisType type,
        @NotBlank String algorithm,
        long datasetId,
        int datasetVersion,
        Map<String, Object> params,
        String target) {
    }

    private static final List<AnalysisSummary> FAKE = List.of(
        new AnalysisSummary(1, AnalysisType.CLUSTERING, "kmeans", 2, AnalysisStatus.DONE, "expert@epiveille.local"),
        new AnalysisSummary(2, AnalysisType.RULES, "fpgrowth", 4, AnalysisStatus.RUNNING, "expert@epiveille.local"),
        new AnalysisSummary(3, AnalysisType.CLASSIFICATION, "random_forest", 5, AnalysisStatus.PENDING,
            "user@epiveille.local"));

    @GetMapping
    public List<AnalysisSummary> list() {
        return FAKE;
    }

    @GetMapping("/{id}")
    public AnalysisSummary get(@PathVariable long id) {
        return FAKE.stream()
            .filter(analysis -> analysis.id() == id)
            .findFirst()
            .orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND, "Analyse introuvable."));
    }

    @PostMapping
    public AnalysisSummary launch(@Valid @RequestBody AnalysisRequest request) {
        throw Todo.notImplemented("Lancement d'une analyse", "lots 2 et 4");
    }
}
