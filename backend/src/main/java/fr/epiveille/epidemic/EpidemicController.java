package fr.epiveille.epidemic;

import fr.epiveille.common.Todo;
import java.util.List;
import java.util.Map;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

/**
 * Résultats calculés chaque semaine sur l'épidémie : prévisions (lot 3), groupes, règles et
 * anomalies (lot 4). Pour l'instant : données fictives, pour que l'interface avance.
 */
@RestController
@RequestMapping("/api")
public class EpidemicController {

    public record Forecast(
        String regionCode, String regionName, String week, int horizonWeeks,
        double value, double lower, double upper, String phase, String modelVersion) {
    }

    public record Cluster(long id, String kind, String name, List<String> members) {
    }

    public record SimilarSeason(String season, double distance) {
    }

    public record Rule(
        long id, List<String> antecedents, List<String> consequents,
        double support, double confidence, double lift, String judgement) {
    }

    public record Propagation(String fromRegion, String toRegion, int lagWeeks, double confidence) {
    }

    public record Anomaly(String regionCode, String week, double score, List<String> indicators) {
    }

    @GetMapping("/forecasts")
    public List<Forecast> forecasts(@RequestParam(required = false) String region) {
        List<Forecast> all = List.of(
            new Forecast("84", "Auvergne-Rhône-Alpes", "2026-S46", 1, 182.0, 150.0, 221.0, "rising", "v3"),
            new Forecast("84", "Auvergne-Rhône-Alpes", "2026-S47", 2, 240.0, 185.0, 310.0, "rising", "v3"),
            new Forecast("11", "Île-de-France", "2026-S46", 1, 120.0, 98.0, 147.0, "calm", "v3"),
            new Forecast("11", "Île-de-France", "2026-S47", 2, 151.0, 112.0, 199.0, "rising", "v3"));
        return region == null ? all : all.stream().filter(f -> f.regionCode().equals(region)).toList();
    }

    @GetMapping("/clusters")
    public List<Cluster> clusters(@RequestParam(defaultValue = "regions") String kind) {
        return List.of(
            new Cluster(1, kind, "Touchées tôt et fortement", List.of("84", "93", "76")),
            new Cluster(2, kind, "Touchées tard et modérément", List.of("53", "52", "28")),
            new Cluster(3, kind, "Intermédiaires", List.of("11", "32", "44", "27", "24", "75")));
    }

    @PatchMapping("/clusters/{id}")
    @PreAuthorize("hasRole('EXPERT')")
    public Cluster rename(@PathVariable long id, @RequestBody Map<String, String> body) {
        throw Todo.notImplemented("Nommer un groupe", "lot 4");
    }

    @GetMapping("/similar-seasons")
    public List<SimilarSeason> similarSeasons(@RequestParam(defaultValue = "84") String region) {
        return List.of(new SimilarSeason("2019-2020", 0.12), new SimilarSeason("2017-2018", 0.19));
    }

    @GetMapping("/rules")
    public List<Rule> rules() {
        return List.of(
            new Rule(1, List.of("sentinelles_forte_hausse", "urgences_0_4_eleve"),
                List.of("hausse_urgences_65_plus_s+1"), 0.07, 0.72, 2.1, "useful"),
            new Rule(2, List.of("fin_decembre", "voisine_en_epidemie"),
                List.of("entree_en_epidemie_s+1"), 0.05, 0.64, 1.7, "pending"));
    }

    @PostMapping("/rules/{id}/judgement")
    @PreAuthorize("hasRole('EXPERT')")
    public Rule judge(@PathVariable long id, @RequestBody Map<String, String> body) {
        throw Todo.notImplemented("Jugement d'une règle", "lot 4");
    }

    @GetMapping("/rules/propagation")
    public List<Propagation> propagation() {
        return List.of(new Propagation("84", "93", 1, 0.71), new Propagation("11", "32", 1, 0.66));
    }

    @GetMapping("/anomalies")
    public List<Anomaly> anomalies() {
        return List.of(new Anomaly("94", "2026-S44", 0.91, List.of("urgences_tous_ages")));
    }
}
