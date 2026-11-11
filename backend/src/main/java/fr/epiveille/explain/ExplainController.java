package fr.epiveille.explain;

import fr.epiveille.common.Todo;
import java.util.Map;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/** Explications d'un modèle ou d'une prédiction, calculées par ml-service (lot 2). */
@RestController
@RequestMapping("/api/explain")
public class ExplainController {

    @PostMapping
    public Map<String, Object> explain(@RequestBody Map<String, Object> body) {
        throw Todo.notImplemented("Explications", "lot 2");
    }
}
