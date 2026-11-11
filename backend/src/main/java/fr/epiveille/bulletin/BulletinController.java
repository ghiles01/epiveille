package fr.epiveille.bulletin;

import java.util.List;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/** Bulletin hebdomadaire rédigé par l'agent (lot 5). Données fictives. */
@RestController
@RequestMapping("/api/bulletins")
public class BulletinController {

    public record Bulletin(String week, String title, String summary, List<String> highlights) {
    }

    @GetMapping("/latest")
    public Bulletin latest() {
        return new Bulletin(
            "2026-S45",
            "Bulletin de démonstration",
            "Données fictives : le bulletin réel sera rédigé par l'agent chaque semaine.",
            List.of(
                "Hausse prévue en Auvergne-Rhône-Alpes à deux semaines",
                "Saison la plus proche : 2019-2020",
                "Modèle de prévision à surveiller : erreur en hausse"));
    }
}
