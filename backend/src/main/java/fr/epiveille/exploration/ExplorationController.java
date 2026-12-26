package fr.epiveille.exploration;

import fr.epiveille.mlclient.ChartResult;
import fr.epiveille.mlclient.CorrelationMatrix;
import fr.epiveille.mlclient.FilterRequest;
import fr.epiveille.mlclient.MlServiceClient;
import fr.epiveille.mlclient.ProfileResult;
import fr.epiveille.mlclient.TargetCorrelations;
import java.util.Map;
import org.springframework.http.ResponseEntity;
import org.springframework.http.converter.HttpMessageNotReadableException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.server.ResponseStatusException;

/** Profil et statistiques d'un jeu de données, calculés par ml-service (lot 1). */
@RestController
@RequestMapping("/api/datasets")
public class ExplorationController {

    private final MlServiceClient ml;

    public ExplorationController(MlServiceClient ml) {
        this.ml = ml;
    }

    @GetMapping("/{id}/profile")
    public ProfileResult profile(@PathVariable long id, @RequestParam(defaultValue = "1") int version) {
        return ml.profile(id, version);
    }

    @GetMapping("/{id}/charts")
    public ChartResult chart(@PathVariable long id, @RequestParam(defaultValue = "1") int version,
            @RequestParam String kind, @RequestParam String x, @RequestParam(required = false) String y) {
        return ml.chart(id, version, kind, x, y);
    }

    @GetMapping("/{id}/correlations")
    public CorrelationMatrix correlations(@PathVariable long id,
            @RequestParam(defaultValue = "1") int version, @RequestParam(defaultValue = "pearson") String method) {
        return ml.correlations(id, version, method);
    }

    @GetMapping("/{id}/correlations/target")
    public TargetCorrelations targetCorrelations(@PathVariable long id,
            @RequestParam(defaultValue = "1") int version, @RequestParam String target) {
        return ml.targetCorrelations(id, version, target);
    }

    @PostMapping("/{id}/profile")
    public ProfileResult filteredProfile(@PathVariable long id, @RequestParam(defaultValue = "1") int version,
            @RequestBody FilterRequest filters) {
        return ml.filteredProfile(id, version, filters);
    }

    @PostMapping("/{id}/charts")
    public ChartResult filteredChart(@PathVariable long id, @RequestParam(defaultValue = "1") int version,
            @RequestParam String kind, @RequestParam String x, @RequestParam(required = false) String y,
            @RequestBody FilterRequest filters) {
        return ml.filteredChart(id, version, kind, x, y, filters);
    }

    @PostMapping("/{id}/correlations")
    public CorrelationMatrix filteredCorrelations(@PathVariable long id,
            @RequestParam(defaultValue = "1") int version, @RequestParam(defaultValue = "pearson") String method,
            @RequestBody FilterRequest filters) {
        return ml.filteredCorrelations(id, version, method, filters);
    }

    @PostMapping("/{id}/correlations/target")
    public TargetCorrelations filteredTarget(@PathVariable long id, @RequestParam(defaultValue = "1") int version,
            @RequestParam String target, @RequestBody FilterRequest filters) {
        return ml.filteredTarget(id, version, target, filters);
    }

    @ExceptionHandler(HttpMessageNotReadableException.class)
    public ResponseEntity<Map<String, String>> invalidRequest() {
        return ResponseEntity.status(422).body(Map.of("message", "Fournissez une liste de filtres valide."));
    }

    /** Rend les erreurs de sélection lisibles par l'interface. */
    @ExceptionHandler(ResponseStatusException.class)
    public ResponseEntity<Map<String, String>> profileError(ResponseStatusException error) {
        int status = error.getStatusCode().value();
        if (status != 404 && status != 422) {
            throw error;
        }
        String message = error.getReason();
        if (message == null || message.isBlank()) {
            message = status == 404 ? "Jeu de données introuvable." : "Sélection invalide.";
        }
        return ResponseEntity.status(status).body(Map.of("message", message));
    }
}
