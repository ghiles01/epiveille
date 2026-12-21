package fr.epiveille.exploration;

import fr.epiveille.mlclient.MlServiceClient;
import fr.epiveille.mlclient.ProfileResult;
import java.util.Map;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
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
