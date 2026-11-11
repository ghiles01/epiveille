package fr.epiveille.monitoring;

import java.util.List;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/** Suivi des modèles : erreur, dérive, stabilité (lot 3). Données fictives. */
@RestController
@RequestMapping("/api/monitoring")
public class MonitoringController {

    public record MetricPoint(String week, String model, String metric, double value, double threshold) {
    }

    private static final List<MetricPoint> FAKE = List.of(
        new MetricPoint("2026-S42", "prevision-grippe", "mae", 10.2, 15.0),
        new MetricPoint("2026-S43", "prevision-grippe", "mae", 11.0, 15.0),
        new MetricPoint("2026-S44", "prevision-grippe", "mae", 13.8, 15.0),
        new MetricPoint("2026-S45", "prevision-grippe", "mae", 16.1, 15.0));

    @GetMapping
    public List<MetricPoint> metrics() {
        return FAKE;
    }
}
