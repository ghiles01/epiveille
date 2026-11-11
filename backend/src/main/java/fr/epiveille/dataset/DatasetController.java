package fr.epiveille.dataset;

import fr.epiveille.common.Todo;
import java.util.List;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.multipart.MultipartFile;
import org.springframework.web.server.ResponseStatusException;

/** Catalogue des jeux de données (lot 1). Pour l'instant : données fictives. */
@RestController
@RequestMapping("/api/datasets")
public class DatasetController {

    public enum Origin { COLLECTED, UPLOADED }

    public record DatasetSummary(long id, String name, Origin origin, int latestVersion, String description) {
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
    public DatasetSummary upload(@RequestParam("file") MultipartFile file) {
        throw Todo.notImplemented("Import de fichier", "lot 1");
    }
}
