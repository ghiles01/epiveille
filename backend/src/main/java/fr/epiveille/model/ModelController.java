package fr.epiveille.model;

import fr.epiveille.common.Todo;
import java.util.List;
import java.util.Map;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/** Modèles en service, challengers, mise en production (lot 3). Données fictives. */
@RestController
@RequestMapping("/api/models")
public class ModelController {

    public record ModelSummary(
        String name,
        String kind,
        int championVersion,
        Integer challengerVersion,
        String metric,
        double championScore,
        Double challengerScore) {
    }

    private static final List<ModelSummary> FAKE = List.of(
        new ModelSummary("prevision-grippe", "forecast", 3, 4, "mae", 12.4, 11.1),
        new ModelSummary("groupes-regions", "clusters", 2, null, "silhouette", 0.41, null),
        new ModelSummary("regles-hausse", "rules", 5, null, "lift_moyen", 1.8, null));

    @GetMapping
    public List<ModelSummary> list() {
        return FAKE;
    }

    /** Met en production un modèle de l'atelier. body : {"analysisId": 3, "schedule": "0 6 * * 4"} */
    @PostMapping("/deploy")
    public ModelSummary deploy(@RequestBody Map<String, Object> body) {
        throw Todo.notImplemented("Mise en production", "lot 3");
    }

    @PostMapping("/{name}/promote")
    @PreAuthorize("hasRole('ADMIN')")
    public ModelSummary promote(@PathVariable String name) {
        throw Todo.notImplemented("Mise en service du challenger", "lot 3");
    }

    @PostMapping("/{name}/rollback")
    @PreAuthorize("hasRole('ADMIN')")
    public ModelSummary rollback(@PathVariable String name) {
        throw Todo.notImplemented("Retour à la version précédente", "lot 3");
    }
}
