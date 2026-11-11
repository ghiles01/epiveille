package fr.epiveille.exploration;

import fr.epiveille.common.Todo;
import java.util.Map;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/** Profil et statistiques d'un jeu de données, calculés par ml-service (lot 1). */
@RestController
@RequestMapping("/api/datasets")
public class ExplorationController {

    @GetMapping("/{id}/profile")
    public Map<String, Object> profile(@PathVariable long id) {
        throw Todo.notImplemented("Profil d'un jeu de données", "lot 1");
    }
}
