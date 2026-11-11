package fr.epiveille.query;

import fr.epiveille.common.Todo;
import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import java.util.Map;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/** Interrogation des données : SQL, Python et langage naturel (lot 5). */
@RestController
@RequestMapping("/api/query")
public class QueryController {

    public record SqlRequest(@NotBlank String sql) {
    }

    public record PythonRequest(@NotBlank String code, long datasetId, int version) {
    }

    public record NaturalRequest(@NotBlank String question, Long conversationId) {
    }

    /** Exécutée avec le compte en lecture seule, après contrôle par SqlGuard. */
    @PostMapping("/sql")
    public Map<String, Object> sql(@Valid @RequestBody SqlRequest request) {
        throw Todo.notImplemented("Requête SQL", "lot 5");
    }

    /** Transmise à ml-service, qui l'exécute dans la sandbox. */
    @PostMapping("/python")
    public Map<String, Object> python(@Valid @RequestBody PythonRequest request) {
        throw Todo.notImplemented("Code Python", "lot 5");
    }

    /** Traduite en SQL ou en Python, montrée à l'utilisateur, puis exécutée après accord. */
    @PostMapping("/natural")
    public Map<String, Object> natural(@Valid @RequestBody NaturalRequest request) {
        throw Todo.notImplemented("Question en langage naturel", "lot 5");
    }
}
