package fr.epiveille.dataset;

import fr.epiveille.mlclient.DatasetSummary;
import fr.epiveille.mlclient.DatasetSummary.Origin;
import fr.epiveille.mlclient.MlServiceClient;
import java.util.List;
import java.util.Map;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.multipart.MultipartFile;
import org.springframework.web.server.ResponseStatusException;

/** Catalogue des jeux de données (lot 1). Seules les consultations restent fictives. */
@RestController
@RequestMapping("/api/datasets")
public class DatasetController {

    private final MlServiceClient ml;

    public DatasetController(MlServiceClient ml) {
        this.ml = ml;
    }

    /** Données fictives du squelette, à remplacer par la base (lot 1). */
    private static final List<DatasetSummary> FAKE = List.of(
        new DatasetSummary(1, "Table de prévision", Origin.COLLECTED, 1,
            "Une ligne par région, semaine et classe d'âge."),
        new DatasetSummary(2, "Profils de saisons", Origin.COLLECTED, 1,
            "Une ligne par région et saison."),
        new DatasetSummary(3, "Courbes de saisons", Origin.COLLECTED, 1,
            "La courbe hebdomadaire de chaque saison."),
        new DatasetSummary(4, "Table des événements", Origin.COLLECTED, 1,
            "Les événements de chaque semaine, pour les règles d'association."),
        new DatasetSummary(5, "Démonstration", Origin.UPLOADED, 1,
            "Jeu de démonstration de l'atelier."));

    @GetMapping
    public List<DatasetSummary> list() {
        return FAKE;
    }

    @GetMapping("/{id}")
    public DatasetSummary get(@PathVariable long id) {
        return FAKE.stream()
            .filter(dataset -> dataset.id() == id)
            .findFirst()
            .orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND, "Jeu de données introuvable."));
    }

    @PostMapping(consumes = MediaType.MULTIPART_FORM_DATA_VALUE)
    @ResponseStatus(HttpStatus.CREATED)
    public DatasetSummary upload(@RequestParam("file") MultipartFile file) {
        return ml.uploadDataset(file);
    }

    /** Transmet à l'interface le motif de validation fourni par ml-service. */
    @ExceptionHandler(ResponseStatusException.class)
    public ResponseEntity<Map<String, String>> validationError(ResponseStatusException error) {
        if (error.getStatusCode().value() != 422) {
            throw error;
        }
        String message = error.getReason();
        if (message == null || message.isBlank()) {
            message = "Le fichier importé est invalide.";
        }
        return ResponseEntity.status(error.getStatusCode()).body(Map.of("message", message));
    }
}
