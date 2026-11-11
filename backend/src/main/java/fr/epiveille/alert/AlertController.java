package fr.epiveille.alert;

import fr.epiveille.common.Todo;
import jakarta.validation.Valid;
import jakarta.validation.constraints.NotNull;
import java.util.List;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/** Alertes préparées par l'agent, validées par un expert (lot 5). Données fictives. */
@RestController
@RequestMapping("/api/alerts")
public class AlertController {

    public enum Level { INFO, WARNING, ALERT }

    public enum Decision { PENDING, VALIDATED, REJECTED, CORRECTED }

    public record AlertSummary(long id, String regionCode, String week, Level level, String reason, Decision decision) {
    }

    public record DecisionRequest(@NotNull Decision decision, Level correctedLevel, String comment) {
    }

    private static final List<AlertSummary> FAKE = List.of(
        new AlertSummary(1, "84", "2026-S46", Level.ALERT,
            "Prévision au-dessus du seuil chez les 65 ans et plus", Decision.PENDING),
        new AlertSummary(2, "93", "2026-S46", Level.WARNING,
            "Règle de propagation déclenchée depuis Auvergne-Rhône-Alpes", Decision.PENDING));

    @GetMapping
    public List<AlertSummary> list() {
        return FAKE;
    }

    @PostMapping("/{id}/decision")
    @PreAuthorize("hasRole('EXPERT')")
    public AlertSummary decide(@PathVariable long id, @Valid @RequestBody DecisionRequest request) {
        throw Todo.notImplemented("Décision sur une alerte", "lot 5");
    }
}
