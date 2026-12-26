package fr.epiveille.preprocessing;

import fr.epiveille.mlclient.AlgorithmInfo;
import fr.epiveille.mlclient.MlServiceClient;
import fr.epiveille.mlclient.PreviewRequest;
import fr.epiveille.mlclient.PreviewResult;
import java.util.List;
import java.util.Map;
import org.springframework.http.HttpStatusCode;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.server.ResponseStatusException;
import tools.jackson.core.JacksonException;
import tools.jackson.databind.JsonNode;
import tools.jackson.databind.json.JsonMapper;

/** Étapes de prétraitement et aperçu d'une recette (lot 2). */
@RestController
@RequestMapping("/api/preprocessing")
public class PreprocessingController {

    private final MlServiceClient ml;
    private final JsonMapper mapper;

    public PreprocessingController(MlServiceClient ml, JsonMapper mapper) {
        this.ml = ml;
        this.mapper = mapper;
    }

    /** Les étapes disponibles, lues dans le registre de ml-service. */
    @GetMapping("/steps")
    public List<AlgorithmInfo> steps() {
        return ml.algorithms("preprocessing");
    }

    @PostMapping("/preview")
    public PreviewResult preview(@RequestBody JsonNode body) {
        // Après conversion en record, un champ absent et un null explicite seraient indiscernables.
        if (!body.isObject()) {
            throw new ResponseStatusException(HttpStatusCode.valueOf(422),
                "La demande de prévisualisation doit être un objet.");
        }
        if (body.has("rows") && !body.path("rows").isIntegralNumber()) {
            throw new ResponseStatusException(HttpStatusCode.valueOf(422),
                "Indiquez un nombre de lignes (rows) ou omettez ce champ.");
        }
        JsonNode steps = body.path("recipe").path("steps");
        for (int i = 0; i < steps.size(); i++) {
            JsonNode step = steps.path(i);
            if (step.has("params") && !step.path("params").isObject()) {
                throw new ResponseStatusException(HttpStatusCode.valueOf(422),
                    "Étape " + (i + 1) + " : fournissez un objet de réglages (params) ou omettez ce champ.");
            }
        }
        PreviewRequest request;
        try {
            request = mapper.treeToValue(body, PreviewRequest.class);
        } catch (JacksonException error) {
            throw new ResponseStatusException(HttpStatusCode.valueOf(422),
                "Vérifiez le format des champs de la demande de prévisualisation.", error);
        }
        return ml.preview(request);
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
