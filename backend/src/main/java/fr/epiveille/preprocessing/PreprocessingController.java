package fr.epiveille.preprocessing;

import fr.epiveille.mlclient.AlgorithmInfo;
import fr.epiveille.mlclient.MlServiceClient;
import fr.epiveille.mlclient.PreviewRequest;
import fr.epiveille.mlclient.PreviewResult;
import java.util.List;
import java.util.Map;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.server.ResponseStatusException;

/** Étapes de prétraitement et aperçu d'une recette (lot 2). */
@RestController
@RequestMapping("/api/preprocessing")
public class PreprocessingController {

    private final MlServiceClient ml;

    public PreprocessingController(MlServiceClient ml) {
        this.ml = ml;
    }

    /** Les étapes disponibles, lues dans le registre de ml-service. */
    @GetMapping("/steps")
    public List<AlgorithmInfo> steps() {
        return ml.algorithms("preprocessing");
    }

    @PostMapping("/preview")
    public PreviewResult preview(@RequestBody PreviewRequest body) {
        return ml.preview(body);
    }

    /** Transmet les erreurs de sélection et de réglage à l'atelier. */
    @ExceptionHandler(ResponseStatusException.class)
    public ResponseEntity<Map<String, String>> previewError(ResponseStatusException error) {
        int status = error.getStatusCode().value();
        if (status != 404 && status != 422) {
            throw error;
        }
        String message = error.getReason();
        if (message == null || message.isBlank()) {
            message = status == 404 ? "Jeu de données ou étape introuvable." : "Recette invalide.";
        }
        return ResponseEntity.status(status).body(Map.of("message", message));
    }
}
