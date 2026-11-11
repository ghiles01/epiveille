package fr.epiveille.preprocessing;

import fr.epiveille.common.Todo;
import fr.epiveille.mlclient.AlgorithmInfo;
import fr.epiveille.mlclient.MlServiceClient;
import java.util.List;
import java.util.Map;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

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
    public Map<String, Object> preview(@RequestBody Map<String, Object> body) {
        throw Todo.notImplemented("Aperçu du prétraitement", "lot 2");
    }
}
